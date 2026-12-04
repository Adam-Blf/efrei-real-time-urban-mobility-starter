"""Shared fixtures: in-memory SQLite engine seeded through the real ETL path."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine

from mobility import pg_store, transform

SNAPSHOT_TS = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
EPOCH = int(SNAPSHOT_TS.timestamp()) - 60


def raw_vehicle(bike_id: str, fuel: float | None, range_m: float | None, disabled=False, reserved=False, **kw):
    item = {
        "bike_id": bike_id,
        "vehicle_type_id": kw.pop("vehicle_type_id", "dott_bicycle"),
        "lat": kw.pop("lat", 48.8566),
        "lon": kw.pop("lon", 2.3522),
        "current_fuel_percent": fuel,
        "current_range_meters": range_m,
        "is_disabled": disabled,
        "is_reserved": reserved,
        "last_reported": kw.pop("last_reported", EPOCH),
    }
    item.update(kw)
    return item


RAW_VEHICLES = [
    raw_vehicle("b1", 0.10, 8000),  # critical, available
    raw_vehicle("b2", 0.30, 25000),  # low, available
    raw_vehicle("b3", 0.85, 70000),  # ok, available
    raw_vehicle("b4", 0.50, 45000, disabled=True),  # ok, disabled
    raw_vehicle("b5", 0.15, 12000, reserved=True),  # critical, reserved
    raw_vehicle("b6", None, None),  # unknown battery
]

WEATHER_PAYLOAD = {
    "current": {
        "time": "2026-12-04T13:00",
        "temperature_2m": 8.5,
        "relative_humidity_2m": 81,
        "precipitation": 0.2,
        "wind_speed_10m": 12.0,
    }
}


@pytest.fixture()
def engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    pg_store.init_schema(eng)
    return eng


@pytest.fixture()
def seeded_engine(engine):
    frame = transform.clean_vehicles(RAW_VEHICLES, SNAPSHOT_TS)
    weather = transform.parse_weather(WEATHER_PAYLOAD)
    pg_store.replace_current(engine, frame)
    pg_store.save_aggregate(engine, transform.aggregate(frame, SNAPSHOT_TS, weather))
    pg_store.save_weather(engine, SNAPSHOT_TS, weather)
    pg_store.record_run(engine, SNAPSHOT_TS, "success", len(frame), 1.234)
    return engine


@pytest.fixture()
def sample_payload():
    path = Path(__file__).resolve().parents[1] / "data" / "sample.json"
    return json.loads(path.read_text(encoding="utf-8"))
