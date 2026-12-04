"""PostgreSQL schema and write path (SQLAlchemy Core, portable to SQLite for tests).

Role of PostgreSQL: current state of the fleet (one row per vehicle, replaced at each
ingestion), per-snapshot aggregates used by the time series, weather observations and
an audit trail of ingestion runs. Cassandra keeps the full per-vehicle history.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Engine,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    insert,
)

metadata = MetaData()

vehicles_current = Table(
    "vehicles_current",
    metadata,
    Column("bike_id", String(64), primary_key=True),
    Column("snapshot_ts", DateTime(timezone=True), nullable=False),
    Column("vehicle_type_id", String(64), nullable=False),
    Column("lat", Float, nullable=False),
    Column("lon", Float, nullable=False),
    Column("battery_pct", Float),
    Column("range_km", Float),
    Column("is_disabled", Boolean, nullable=False),
    Column("is_reserved", Boolean, nullable=False),
    Column("is_available_est", Boolean, nullable=False),
    Column("last_reported", DateTime(timezone=True)),
)

snapshot_aggregates = Table(
    "snapshot_aggregates",
    metadata,
    Column("snapshot_ts", DateTime(timezone=True), primary_key=True),
    Column("total", Integer, nullable=False),
    Column("available", Integer, nullable=False),
    Column("disabled", Integer, nullable=False),
    Column("reserved", Integer, nullable=False),
    Column("critical", Integer, nullable=False),
    Column("low", Integer, nullable=False),
    Column("avg_battery", Float),
    Column("avg_range_km", Float),
    Column("temperature_c", Float),
    Column("humidity_pct", Float),
    Column("precipitation_mm", Float),
    Column("wind_kmh", Float),
)

weather_observations = Table(
    "weather_observations",
    metadata,
    Column("snapshot_ts", DateTime(timezone=True), primary_key=True),
    Column("observed_at", DateTime(timezone=True)),
    Column("temperature_c", Float),
    Column("humidity_pct", Float),
    Column("precipitation_mm", Float),
    Column("wind_kmh", Float),
)

ingestion_runs = Table(
    "ingestion_runs",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("snapshot_ts", DateTime(timezone=True), nullable=False),
    Column("status", String(16), nullable=False),
    Column("vehicles", Integer, nullable=False, default=0),
    Column("duration_s", Float, nullable=False, default=0.0),
    Column("error", Text),
)


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True, future=True)


def init_schema(engine: Engine) -> None:
    metadata.create_all(engine)


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    clean = frame.astype(object).where(pd.notna(frame), None)
    return clean.to_dict(orient="records")


def replace_current(engine: Engine, frame: pd.DataFrame) -> int:
    """Atomically replace the current fleet state with the new snapshot."""
    records = _records(frame)
    with engine.begin() as conn:
        conn.execute(delete(vehicles_current))
        if records:
            conn.execute(insert(vehicles_current), records)
    return len(records)


def save_aggregate(engine: Engine, aggregate: dict[str, Any]) -> None:
    with engine.begin() as conn:
        conn.execute(
            delete(snapshot_aggregates).where(
                snapshot_aggregates.c.snapshot_ts == aggregate["snapshot_ts"]
            )
        )
        conn.execute(insert(snapshot_aggregates), [aggregate])


def save_weather(engine: Engine, snapshot_ts: datetime, weather: dict[str, Any]) -> None:
    row = {"snapshot_ts": snapshot_ts, **weather}
    with engine.begin() as conn:
        conn.execute(
            delete(weather_observations).where(weather_observations.c.snapshot_ts == snapshot_ts)
        )
        conn.execute(insert(weather_observations), [row])


def record_run(
    engine: Engine,
    snapshot_ts: datetime,
    status: str,
    vehicles: int,
    duration_s: float,
    error: str | None = None,
) -> None:
    with engine.begin() as conn:
        conn.execute(
            insert(ingestion_runs),
            [
                {
                    "snapshot_ts": snapshot_ts,
                    "status": status,
                    "vehicles": vehicles,
                    "duration_s": round(duration_s, 3),
                    "error": (error or "")[:2000] or None,
                }
            ],
        )
