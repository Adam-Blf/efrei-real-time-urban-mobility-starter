import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from mobility.api.app import create_app
from mobility.api.deps import get_engine


@pytest.fixture()
def client(seeded_engine):
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: seeded_engine
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def empty_client(engine):
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: engine
    return TestClient(app)


def test_health_ok(client):
    for path in ("/health", "/api/health"):
        r = client.get(path)
        assert r.status_code == 200 and r.json()["database"] == "up"
    assert client.get("/livez").json() == {"status": "alive"}


def test_health_degraded_when_database_down(tmp_path):
    app = create_app()
    broken = create_engine(f"sqlite:///{tmp_path / 'missing' / 'db.sqlite'}")
    app.dependency_overrides[get_engine] = lambda: broken
    r = TestClient(app).get("/health")
    assert r.status_code == 503 and r.json()["status"] == "degraded"


def test_kpis(client):
    body = client.get("/api/v1/kpis").json()
    assert body["total"] == 6 and body["critical"] == 2 and body["last_ingestion"]["status"] == "success"


def test_critical_use_case(client):
    body = client.get("/api/v1/vehicles", params={"battery_max": 20}).json()
    assert body["count"] == 2
    assert all(v["battery_pct"] < 20 and v["battery_level"] == "critical" for v in body["items"])


def test_vehicle_filters_and_detail(client):
    assert client.get("/api/v1/vehicles", params={"available": "false"}).json()["count"] == 2
    assert client.get("/api/v1/vehicles", params={"limit": 1}).json()["count"] == 1
    assert client.get("/api/v1/vehicles/b3").json()["battery_level"] == "ok"
    r = client.get("/api/v1/vehicles/unknown")
    assert r.status_code == 404 and r.json() == {"detail": "Vehicle not found"}


@pytest.mark.parametrize(
    "params",
    [{"battery_min": 50, "battery_max": 10}, {"range_min": 9, "range_max": 1}, {"battery_min": 150}, {"limit": 0}],
)
def test_invalid_filters_return_422(client, params):
    assert client.get("/api/v1/vehicles", params=params).status_code == 422


def test_stats_endpoints(client):
    assert len(client.get("/api/v1/stats/battery-distribution").json()) == 5
    assert len(client.get("/api/v1/stats/range-distribution").json()) == 6
    assert {s["status"] for s in client.get("/api/v1/stats/status").json()} == {"available", "reserved", "disabled"}
    assert client.get("/api/v1/vehicle-types").json() == ["dott_bicycle"]


def test_timeseries_weather_ingestion(client):
    assert len(client.get("/api/v1/timeseries").json()) == 1
    r = client.get("/api/v1/timeseries", params={"start": "2026-12-05T00:00:00Z", "end": "2026-12-01T00:00:00Z"})
    assert r.status_code == 422
    assert client.get("/api/v1/weather/latest").json()["temperature_c"] == 8.5
    assert client.get("/api/v1/ingestion/latest").json()["vehicles"] == 6


def test_empty_database_404s(empty_client):
    assert empty_client.get("/api/v1/weather/latest").status_code == 404
    assert empty_client.get("/api/v1/ingestion/latest").status_code == 404


def test_unhandled_error_hides_stack_trace(seeded_engine, monkeypatch):
    from mobility import queries

    def boom(*_args, **_kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(queries, "kpis", boom)
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: seeded_engine
    r = TestClient(app, raise_server_exceptions=False).get("/api/v1/kpis")
    assert r.status_code == 500 and r.json() == {"detail": "Internal server error"}
    assert "secret" not in r.text


def test_metrics_and_openapi(client):
    client.get("/api/v1/kpis")
    assert "http_requests_total" in client.get("/metrics").text
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/vehicles" in paths and "/health" in paths
