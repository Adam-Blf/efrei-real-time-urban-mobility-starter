from datetime import timedelta

from mobility import pg_store, queries, transform
from mobility.queries import VehicleFilter
from tests.conftest import RAW_VEHICLES, SNAPSHOT_TS


def test_replace_current_is_idempotent(engine):
    frame = transform.clean_vehicles(RAW_VEHICLES, SNAPSHOT_TS)
    assert pg_store.replace_current(engine, frame) == 6
    assert pg_store.replace_current(engine, frame.head(2)) == 2
    assert len(queries.list_vehicles(engine, VehicleFilter())) == 2


def test_kpis(seeded_engine):
    k = queries.kpis(seeded_engine, VehicleFilter())
    assert (k["total"], k["available"], k["disabled"], k["reserved"], k["critical"], k["low"]) == (6, 4, 1, 1, 2, 1)
    assert k["avg_range_km"] == 32.0
    assert k["last_ingestion"]["status"] == "success"


def test_kpis_with_filter_critical_only(seeded_engine):
    k = queries.kpis(seeded_engine, VehicleFilter(battery_max=20))
    assert k["total"] == 2 and k["critical"] == 2


def test_list_vehicles_filters(seeded_engine):
    def ids(**kw):
        return [v["bike_id"] for v in queries.list_vehicles(seeded_engine, VehicleFilter(**kw))]

    assert ids(battery_max=20) == ["b1", "b5"]
    assert ids(battery_min=40) == ["b3", "b4"]
    assert ids(range_min=20, range_max=50) == ["b2", "b4"]
    assert ids(available=False) == ["b4", "b5"]
    assert ids(vehicle_type="scooter") == []
    assert len(queries.list_vehicles(seeded_engine, VehicleFilter(), limit=3)) == 3


def test_get_vehicle(seeded_engine):
    v = queries.get_vehicle(seeded_engine, "b1")
    assert v["battery_level"] == "critical"
    assert queries.get_vehicle(seeded_engine, "missing") is None


def test_distributions_and_status(seeded_engine):
    battery = {b["bucket"]: b["count"] for b in queries.battery_distribution(seeded_engine, VehicleFilter())}
    assert battery == {"0-20 %": 2, "20-40 %": 1, "40-60 %": 1, "60-80 %": 0, "80-100 %": 1}
    ranges = {b["bucket"]: b["count"] for b in queries.range_distribution(seeded_engine, VehicleFilter())}
    assert ranges["0-10 km"] == 1 and ranges["60-80 km"] == 1 and sum(ranges.values()) == 5
    status = {s["status"]: s["count"] for s in queries.status_breakdown(seeded_engine, VehicleFilter())}
    assert status == {"available": 4, "reserved": 1, "disabled": 1}
    assert queries.vehicle_types(seeded_engine) == ["dott_bicycle"]


def test_timeseries_and_period(seeded_engine):
    later = SNAPSHOT_TS + timedelta(minutes=5)
    frame = transform.clean_vehicles(RAW_VEHICLES[:3], later)
    pg_store.save_aggregate(seeded_engine, transform.aggregate(frame, later, None))
    assert len(queries.timeseries(seeded_engine, None, None)) == 2
    assert len(queries.timeseries(seeded_engine, later, None)) == 1
    assert len(queries.timeseries(seeded_engine, None, SNAPSHOT_TS)) == 1


def test_save_aggregate_overwrites_same_snapshot(seeded_engine):
    frame = transform.clean_vehicles(RAW_VEHICLES[:1], SNAPSHOT_TS)
    pg_store.save_aggregate(seeded_engine, transform.aggregate(frame, SNAPSHOT_TS, None))
    series = queries.timeseries(seeded_engine, None, None)
    assert len(series) == 1 and series[0]["total"] == 1


def test_weather_and_ingestion(seeded_engine, engine):
    assert queries.latest_weather(seeded_engine)["temperature_c"] == 8.5
    assert queries.last_ingestion(seeded_engine)["vehicles"] == 6


def test_empty_database(engine):
    assert queries.latest_weather(engine) is None
    assert queries.last_ingestion(engine) is None
    assert queries.kpis(engine, VehicleFilter())["total"] == 0


def test_record_run_truncates_error(engine):
    pg_store.record_run(engine, SNAPSHOT_TS, "failed", 0, 0.1, "x" * 5000)
    assert len(queries.last_ingestion(engine)["error"]) == 2000
