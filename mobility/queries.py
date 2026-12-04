"""Read path used by the API: KPIs, filtered vehicles, distributions, time series."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import Engine, and_, func, select

from mobility.pg_store import (
    ingestion_runs,
    snapshot_aggregates,
    vehicles_current,
    weather_observations,
)
from mobility.transform import CRITICAL_THRESHOLD, LOW_THRESHOLD, battery_level

BATTERY_BUCKETS = [("0-20 %", 0, 20), ("20-40 %", 20, 40), ("40-60 %", 40, 60), ("60-80 %", 60, 80), ("80-100 %", 80, 101)]
RANGE_BUCKETS_KM = [
    ("0-10 km", 0, 10),
    ("10-20 km", 10, 20),
    ("20-40 km", 20, 40),
    ("40-60 km", 40, 60),
    ("60-80 km", 60, 80),
    ("80+ km", 80, float("inf")),
]


@dataclass(frozen=True)
class VehicleFilter:
    battery_min: float | None = None
    battery_max: float | None = None
    range_min: float | None = None
    range_max: float | None = None
    available: bool | None = None
    vehicle_type: str | None = None


def _conditions(f: VehicleFilter) -> list[Any]:
    c = vehicles_current.c
    conds: list[Any] = []
    if f.battery_min is not None:
        conds.append(c.battery_pct >= f.battery_min)
    if f.battery_max is not None:
        conds.append(c.battery_pct < f.battery_max)
    if f.range_min is not None:
        conds.append(c.range_km >= f.range_min)
    if f.range_max is not None:
        conds.append(c.range_km <= f.range_max)
    if f.available is not None:
        conds.append(c.is_available_est.is_(f.available))
    if f.vehicle_type:
        conds.append(c.vehicle_type_id == f.vehicle_type)
    return conds


def _where(stmt: Any, f: VehicleFilter) -> Any:
    conds = _conditions(f)
    return stmt.where(and_(*conds)) if conds else stmt


def _vehicle_dict(row: Any) -> dict[str, Any]:
    data = dict(row._mapping)
    data["battery_level"] = battery_level(data.get("battery_pct"))
    return data


def list_vehicles(engine: Engine, f: VehicleFilter, limit: int = 6000) -> list[dict[str, Any]]:
    stmt = _where(select(vehicles_current), f).order_by(vehicles_current.c.bike_id).limit(limit)
    with engine.connect() as conn:
        return [_vehicle_dict(r) for r in conn.execute(stmt)]


def get_vehicle(engine: Engine, bike_id: str) -> dict[str, Any] | None:
    stmt = select(vehicles_current).where(vehicles_current.c.bike_id == bike_id)
    with engine.connect() as conn:
        row = conn.execute(stmt).first()
    return _vehicle_dict(row) if row else None


def kpis(engine: Engine, f: VehicleFilter) -> dict[str, Any]:
    c = vehicles_current.c
    stmt = _where(
        select(
            func.count().label("total"),
            func.count().filter(c.is_available_est.is_(True)).label("available"),
            func.count().filter(c.is_disabled.is_(True)).label("disabled"),
            func.count().filter(c.is_reserved.is_(True)).label("reserved"),
            func.count().filter(c.battery_pct < CRITICAL_THRESHOLD).label("critical"),
            func.count()
            .filter(and_(c.battery_pct >= CRITICAL_THRESHOLD, c.battery_pct < LOW_THRESHOLD))
            .label("low"),
            func.avg(c.battery_pct).label("avg_battery"),
            func.avg(c.range_km).label("avg_range_km"),
            func.max(c.snapshot_ts).label("snapshot_ts"),
        ),
        f,
    )
    with engine.connect() as conn:
        row = conn.execute(stmt).one()._mapping
    result = {k: row[k] for k in row.keys()}
    for key in ("total", "available", "disabled", "reserved", "critical", "low"):
        result[key] = int(result[key] or 0)
    for key in ("avg_battery", "avg_range_km"):
        result[key] = None if result[key] is None else round(float(result[key]), 2)
    result["last_ingestion"] = last_ingestion(engine)
    return result


def _bucketize(values: list[float], buckets: list[tuple[str, float, float]]) -> list[dict[str, Any]]:
    return [
        {"bucket": label, "count": sum(low <= v < high for v in values)}
        for label, low, high in buckets
    ]


def battery_distribution(engine: Engine, f: VehicleFilter) -> list[dict[str, Any]]:
    stmt = _where(select(vehicles_current.c.battery_pct), f)
    with engine.connect() as conn:
        values = [r[0] for r in conn.execute(stmt) if r[0] is not None]
    return _bucketize(values, BATTERY_BUCKETS)


def range_distribution(engine: Engine, f: VehicleFilter) -> list[dict[str, Any]]:
    stmt = _where(select(vehicles_current.c.range_km), f)
    with engine.connect() as conn:
        values = [r[0] for r in conn.execute(stmt) if r[0] is not None]
    return _bucketize(values, RANGE_BUCKETS_KM)


def status_breakdown(engine: Engine, f: VehicleFilter) -> list[dict[str, Any]]:
    c = vehicles_current.c
    stmt = _where(select(c.is_disabled, c.is_reserved), f)
    counts = {"available": 0, "reserved": 0, "disabled": 0}
    with engine.connect() as conn:
        for disabled, reserved in conn.execute(stmt):
            if disabled:
                counts["disabled"] += 1
            elif reserved:
                counts["reserved"] += 1
            else:
                counts["available"] += 1
    return [{"status": k, "count": v} for k, v in counts.items()]


def vehicle_types(engine: Engine) -> list[str]:
    stmt = select(vehicles_current.c.vehicle_type_id).distinct().order_by(vehicles_current.c.vehicle_type_id)
    with engine.connect() as conn:
        return [r[0] for r in conn.execute(stmt)]


def timeseries(engine: Engine, start: datetime | None, end: datetime | None) -> list[dict[str, Any]]:
    c = snapshot_aggregates.c
    stmt = select(snapshot_aggregates).order_by(c.snapshot_ts)
    if start is not None:
        stmt = stmt.where(c.snapshot_ts >= start)
    if end is not None:
        stmt = stmt.where(c.snapshot_ts <= end)
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(stmt)]


def latest_weather(engine: Engine) -> dict[str, Any] | None:
    stmt = select(weather_observations).order_by(weather_observations.c.snapshot_ts.desc()).limit(1)
    with engine.connect() as conn:
        row = conn.execute(stmt).first()
    return dict(row._mapping) if row else None


def last_ingestion(engine: Engine) -> dict[str, Any] | None:
    c = ingestion_runs.c
    stmt = select(c.snapshot_ts, c.status, c.vehicles, c.duration_s, c.error).order_by(c.id.desc()).limit(1)
    with engine.connect() as conn:
        row = conn.execute(stmt).first()
    return dict(row._mapping) if row else None
