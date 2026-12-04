from datetime import timedelta

import pandas as pd
import pytest

from mobility import transform
from tests.conftest import EPOCH, RAW_VEHICLES, SNAPSHOT_TS, WEATHER_PAYLOAD, raw_vehicle


@pytest.mark.parametrize(
    ("value", "expected"),
    [(0.18, 18.0), (1, 100.0), (0, 0.0), (55, 55.0), (100, 100.0), (150, None), (-0.1, None),
     (None, None), ("abc", None), (float("nan"), None)],
)
def test_normalize_battery(value, expected):
    assert transform.normalize_battery(value) == expected


@pytest.mark.parametrize(("value", "expected"), [(14500, 14.5), (0, 0.0), (-5, None), (None, None), ("x", None)])
def test_meters_to_km(value, expected):
    assert transform.meters_to_km(value) == expected


def test_parse_epoch_rejects_future_and_invalid():
    assert transform.parse_epoch(EPOCH, SNAPSHOT_TS) is not None
    future = int((SNAPSHOT_TS + timedelta(hours=1)).timestamp())
    assert transform.parse_epoch(future, SNAPSHOT_TS) is None
    assert transform.parse_epoch(0, SNAPSHOT_TS) is None
    assert transform.parse_epoch("bad", SNAPSHOT_TS) is None


@pytest.mark.parametrize(
    ("pct", "level"), [(5, "critical"), (19.9, "critical"), (20, "low"), (39.9, "low"), (40, "ok"), (None, "unknown")]
)
def test_battery_level_thresholds(pct, level):
    assert transform.battery_level(pct) == level


def test_clean_vehicles_types_units_and_availability():
    frame = transform.clean_vehicles(RAW_VEHICLES, SNAPSHOT_TS)
    assert list(frame.columns) == transform.COLUMNS
    assert len(frame) == 6
    b1 = frame.set_index("bike_id").loc["b1"]
    assert b1.battery_pct == 10.0 and b1.range_km == 8.0 and bool(b1.is_available_est)
    assert not frame.set_index("bike_id").loc["b4"].is_available_est
    assert not frame.set_index("bike_id").loc["b5"].is_available_est


def test_clean_vehicles_drops_invalid_rows_and_duplicates():
    raw = [
        raw_vehicle("dup", 0.2, 1000, last_reported=EPOCH - 100),
        raw_vehicle("dup", 0.9, 9000, last_reported=EPOCH),
        raw_vehicle("far", 0.5, 1000, lat=40.0, lon=-3.7),
        raw_vehicle("nolat", 0.5, 1000, lat=None),
        {"vehicle_type_id": "no-id"},
        "not-a-dict",
        raw_vehicle("str-bool", 0.5, 1000, is_disabled="true", vehicle_type_id=None),
    ]
    frame = transform.clean_vehicles(raw, SNAPSHOT_TS).set_index("bike_id")
    assert sorted(frame.index) == ["dup", "str-bool"]
    assert frame.loc["dup"].battery_pct == 90.0
    assert bool(frame.loc["str-bool"].is_disabled)
    assert frame.loc["str-bool"].vehicle_type_id == "unknown"


def test_clean_vehicles_empty():
    frame = transform.clean_vehicles([], SNAPSHOT_TS)
    assert frame.empty and list(frame.columns) == transform.COLUMNS


def test_parse_weather_converts_paris_time_to_utc():
    weather = transform.parse_weather(WEATHER_PAYLOAD)
    assert weather["temperature_c"] == 8.5
    assert weather["humidity_pct"] == 81.0
    assert weather["observed_at"].hour == 12  # 13:00 Paris = 12:00 UTC in winter


def test_parse_weather_handles_missing_and_bad_values():
    weather = transform.parse_weather({"current": {"time": "not-a-date", "temperature_2m": "warm"}})
    assert weather["observed_at"] is None
    assert weather["temperature_c"] is None
    assert transform.parse_weather({})["wind_kmh"] is None


def test_aggregate_counts():
    frame = transform.clean_vehicles(RAW_VEHICLES, SNAPSHOT_TS)
    agg = transform.aggregate(frame, SNAPSHOT_TS, transform.parse_weather(WEATHER_PAYLOAD))
    assert agg["total"] == 6
    assert agg["available"] == 4
    assert agg["disabled"] == 1 and agg["reserved"] == 1
    assert agg["critical"] == 2 and agg["low"] == 1
    assert agg["avg_battery"] == pytest.approx((10 + 30 + 85 + 50 + 15) / 5, abs=0.01)
    assert agg["temperature_c"] == 8.5


def test_aggregate_empty_frame():
    agg = transform.aggregate(pd.DataFrame(columns=transform.COLUMNS), SNAPSHOT_TS, None)
    assert agg["total"] == 0 and agg["avg_battery"] is None and agg["avg_range_km"] is None


def test_sample_file_goes_through_etl(sample_payload):
    frame = transform.clean_vehicles(sample_payload["vehicles"], SNAPSHOT_TS)
    assert len(frame) == len(sample_payload["vehicles"])
    assert frame["battery_pct"].between(0, 100).all()
