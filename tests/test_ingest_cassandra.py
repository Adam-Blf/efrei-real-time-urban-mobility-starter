import pytest

from mobility import cassandra_store, ingest, queries, transform
from mobility.config import Settings
from mobility.queries import VehicleFilter
from starter.api.dott_api import GBFSError
from starter.api.weather_api import WeatherAPIError
from tests.conftest import RAW_VEHICLES, SNAPSHOT_TS, WEATHER_PAYLOAD


class FakePrepared:
    def __init__(self, query):
        self.query = query
        self.consistency_level = None


class FakeSession:
    def __init__(self, fail=False):
        self.statements = []
        self.fail = fail

    def prepare(self, query):
        return FakePrepared(query)

    def execute(self, query, parameters=None):
        if self.fail:
            raise RuntimeError("Cassandra unavailable: not enough replicas")
        self.statements.append((query, parameters))


def settings():
    return Settings(database_url="sqlite://", cassandra_hosts=("c0",))


def test_keyspace_uses_rf3():
    cql = cassandra_store.keyspace_cql("mobility", 3)
    assert "NetworkTopologyStrategy" in cql and "'datacenter1': 3" in cql


def test_init_schema_creates_keyspace_and_tables():
    session = FakeSession()
    cassandra_store.init_schema(session, "mobility", 3)
    assert len(session.statements) == 3
    assert "PRIMARY KEY ((snapshot_date), snapshot_ts, bike_id)" in session.statements[1][0]


def test_write_snapshot_writes_two_rows_per_vehicle():
    session = FakeSession()
    frame = transform.clean_vehicles(RAW_VEHICLES, SNAPSHOT_TS)
    assert cassandra_store.write_snapshot(session, "mobility", frame, "quorum") == 6
    assert len(session.statements) == 12
    query, params = session.statements[0]
    assert params[0] == SNAPSHOT_TS.date() and params[2] == "b1"
    assert str(query.consistency_level).endswith("QUORUM") or query.consistency_level == 4


def test_write_snapshot_rejects_unknown_consistency():
    with pytest.raises(ValueError):
        cassandra_store.write_snapshot(FakeSession(), "mobility", transform.clean_vehicles([], SNAPSHOT_TS), "MAYBE")


def test_ingest_success_with_cassandra(engine):
    session = FakeSession()
    result = ingest.run(settings(), engine, session, lambda: RAW_VEHICLES, lambda lat, lon: WEATHER_PAYLOAD, 0)
    assert result.status == "success" and result.vehicles == 6 and result.cassandra_rows == 6
    assert queries.kpis(engine, VehicleFilter())["total"] == 6
    assert queries.latest_weather(engine)["wind_kmh"] == 12.0


def test_ingest_weather_down_is_partial(engine):
    def weather_down(lat, lon):
        raise WeatherAPIError("timeout")

    result = ingest.run(settings(), engine, None, lambda: RAW_VEHICLES, weather_down, 0)
    assert result.status == "partial" and "weather" in result.error
    assert queries.latest_weather(engine) is None


def test_ingest_cassandra_down_keeps_postgres(engine):
    result = ingest.run(settings(), engine, FakeSession(fail=True), lambda: RAW_VEHICLES,
                        lambda lat, lon: WEATHER_PAYLOAD, 0)
    assert result.status == "partial" and "cassandra" in result.error
    assert queries.kpis(engine, VehicleFilter())["total"] == 6


def test_ingest_dott_down_records_failure_and_keeps_previous(seeded_engine):
    calls = {"n": 0}

    def dott_down():
        calls["n"] += 1
        raise GBFSError("503")

    result = ingest.run(settings(), seeded_engine, None, dott_down, lambda lat, lon: WEATHER_PAYLOAD, 0)
    assert result.status == "failed" and calls["n"] == 3
    assert queries.kpis(seeded_engine, VehicleFilter())["total"] == 6
    assert queries.last_ingestion(seeded_engine)["status"] == "failed"


def test_retry_recovers_after_transient_error():
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise GBFSError("blip")
        return ["ok"]

    assert ingest._retry(flaky, delay_s=0) == ["ok"]


def test_ingest_cassandra_unreachable_at_connect_still_feeds_postgres(engine):
    def unreachable():
        raise RuntimeError("NoHostAvailable: Unable to connect to any servers")

    result = ingest.run(settings(), engine, None, lambda: RAW_VEHICLES, lambda lat, lon: WEATHER_PAYLOAD, 0,
                        cassandra_connect=unreachable)
    assert result.status == "partial" and "cassandra" in result.error and result.cassandra_rows == 0
    assert queries.kpis(engine, VehicleFilter())["total"] == 6


def test_ingest_connects_lazily_to_cassandra(engine):
    session = FakeSession()
    result = ingest.run(settings(), engine, None, lambda: RAW_VEHICLES, lambda lat, lon: WEATHER_PAYLOAD, 0,
                        cassandra_connect=lambda: session)
    assert result.status == "success" and result.cassandra_rows == 6
