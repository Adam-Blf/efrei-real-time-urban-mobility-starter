"""ETL entry point: extract Dott + Open-Meteo, transform, load PostgreSQL and Cassandra.

Run once per invocation (Kubernetes CronJob every 5 minutes):
    python -m mobility.ingest
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from sqlalchemy import Engine

from mobility import pg_store, transform
from mobility.config import Settings, get_settings
from starter.api.dott_api import GBFSError, get_vehicles
from starter.api.weather_api import WeatherAPIError, get_current_weather

log = logging.getLogger("mobility.ingest")


@dataclass
class IngestResult:
    snapshot_ts: datetime
    status: str
    vehicles: int
    cassandra_rows: int
    error: str | None = None


def _retry(fn: Callable[[], Any], attempts: int = 3, delay_s: float = 2.0) -> Any:
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except (GBFSError, WeatherAPIError) as exc:
            last = exc
            log.warning("attempt %s/%s failed: %s", attempt, attempts, exc)
            if attempt < attempts:
                time.sleep(delay_s * attempt)
    assert last is not None
    raise last


def run(
    settings: Settings,
    engine: Engine,
    cassandra_session: Any | None = None,
    fetch_vehicles: Callable[[], list[dict[str, Any]]] = get_vehicles,
    fetch_weather: Callable[..., dict[str, Any]] = get_current_weather,
    retry_delay_s: float = 2.0,
    cassandra_connect: Callable[[], Any] | None = None,
) -> IngestResult:
    """Run one ingestion cycle. Never raises: failures are recorded in ingestion_runs."""
    started = time.monotonic()
    snapshot_ts = datetime.now(timezone.utc).replace(microsecond=0)
    pg_store.init_schema(engine)
    try:
        raw = _retry(fetch_vehicles, delay_s=retry_delay_s)
    except GBFSError as exc:
        pg_store.record_run(engine, snapshot_ts, "failed", 0, time.monotonic() - started, str(exc))
        log.error("Dott source unavailable, keeping previous snapshot: %s", exc)
        return IngestResult(snapshot_ts, "failed", 0, 0, str(exc))

    weather: dict[str, Any] | None = None
    errors: list[str] = []
    try:
        payload = _retry(
            lambda: fetch_weather(settings.weather_latitude, settings.weather_longitude),
            delay_s=retry_delay_s,
        )
        weather = transform.parse_weather(payload)
    except WeatherAPIError as exc:
        errors.append(f"weather: {exc}")
        log.warning("Weather unavailable, snapshot stored without weather: %s", exc)

    frame = transform.clean_vehicles(raw, snapshot_ts)
    aggregate = transform.aggregate(frame, snapshot_ts, weather)
    pg_store.replace_current(engine, frame)
    pg_store.save_aggregate(engine, aggregate)
    if weather is not None:
        pg_store.save_weather(engine, snapshot_ts, weather)

    cassandra_rows = 0
    if cassandra_session is None and cassandra_connect is not None:
        try:
            cassandra_session = cassandra_connect()
        except Exception as exc:  # noqa: BLE001 - history must not block current state
            errors.append(f"cassandra: {exc}")
            log.error("Cassandra unreachable, history skipped for this snapshot: %s", exc)
    if cassandra_session is not None:
        from mobility import cassandra_store

        try:
            cassandra_rows = cassandra_store.write_snapshot(
                cassandra_session, settings.cassandra_keyspace, frame, settings.cassandra_write_consistency
            )
        except Exception as exc:  # noqa: BLE001 - history must not block current state
            errors.append(f"cassandra: {exc}")
            log.error("Cassandra write failed: %s", exc)

    status = "success" if not errors else "partial"
    error = "; ".join(errors) or None
    pg_store.record_run(engine, snapshot_ts, status, len(frame), time.monotonic() - started, error)
    log.info("snapshot %s: %s vehicles (%s raw), cassandra=%s, status=%s",
             snapshot_ts.isoformat(), len(frame), len(raw), cassandra_rows, status)
    return IngestResult(snapshot_ts, status, len(frame), cassandra_rows, error)


def main() -> int:  # pragma: no cover - wiring only, exercised in the cluster
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()
    engine = pg_store.make_engine(settings.database_url)
    connect = None
    if settings.cassandra_hosts:
        from mobility import cassandra_store

        def connect() -> Any:
            return cassandra_store.connect(
                settings.cassandra_hosts, settings.cassandra_keyspace, settings.cassandra_replication_factor
            )

    result = run(settings, engine, cassandra_connect=connect)
    return 0 if result.status != "failed" else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
