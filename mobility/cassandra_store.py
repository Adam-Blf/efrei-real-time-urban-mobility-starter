"""Cassandra history store: one row per vehicle per snapshot, keyspace RF=3.

Tables
- vehicle_snapshots: PRIMARY KEY ((snapshot_date), snapshot_ts, bike_id)
  partition = one day, clustering by time DESC, so "a day of snapshots" is one partition.
- vehicle_history: PRIMARY KEY ((bike_id), snapshot_ts)
  history of a single vehicle, newest first.
"""
from __future__ import annotations

import logging
from typing import Any, Protocol

import pandas as pd

log = logging.getLogger(__name__)

CONSISTENCY_LEVELS = {"ONE", "TWO", "QUORUM", "ALL", "LOCAL_QUORUM", "LOCAL_ONE"}


class SessionLike(Protocol):  # pragma: no cover - typing helper
    def execute(self, query: Any, parameters: Any = None) -> Any: ...

    def prepare(self, query: str) -> Any: ...


def keyspace_cql(keyspace: str, replication_factor: int) -> str:
    return (
        f"CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH replication = "
        f"{{'class': 'NetworkTopologyStrategy', 'datacenter1': {int(replication_factor)}}}"
    )


def tables_cql(keyspace: str) -> list[str]:
    return [
        f"""CREATE TABLE IF NOT EXISTS {keyspace}.vehicle_snapshots (
            snapshot_date date, snapshot_ts timestamp, bike_id text,
            vehicle_type_id text, lat double, lon double,
            battery_pct double, range_km double,
            is_disabled boolean, is_reserved boolean, is_available_est boolean,
            last_reported timestamp,
            PRIMARY KEY ((snapshot_date), snapshot_ts, bike_id)
        ) WITH CLUSTERING ORDER BY (snapshot_ts DESC, bike_id ASC)""",
        f"""CREATE TABLE IF NOT EXISTS {keyspace}.vehicle_history (
            bike_id text, snapshot_ts timestamp,
            battery_pct double, range_km double, lat double, lon double,
            is_available_est boolean,
            PRIMARY KEY ((bike_id), snapshot_ts)
        ) WITH CLUSTERING ORDER BY (snapshot_ts DESC)""",
    ]


def init_schema(session: SessionLike, keyspace: str, replication_factor: int) -> None:
    session.execute(keyspace_cql(keyspace, replication_factor))
    for statement in tables_cql(keyspace):
        session.execute(statement)


def _clean(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    return value


def write_snapshot(session: SessionLike, keyspace: str, frame: pd.DataFrame, consistency: str = "QUORUM") -> int:
    """Write every vehicle of the snapshot to both history tables."""
    level = consistency.upper()
    if level not in CONSISTENCY_LEVELS:
        raise ValueError(f"Unsupported consistency level: {consistency}")
    snap = session.prepare(
        f"INSERT INTO {keyspace}.vehicle_snapshots (snapshot_date, snapshot_ts, bike_id, "
        "vehicle_type_id, lat, lon, battery_pct, range_km, is_disabled, is_reserved, "
        "is_available_est, last_reported) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
    )
    hist = session.prepare(
        f"INSERT INTO {keyspace}.vehicle_history (bike_id, snapshot_ts, battery_pct, "
        "range_km, lat, lon, is_available_est) VALUES (?,?,?,?,?,?,?)"
    )
    _set_consistency(snap, level)
    _set_consistency(hist, level)
    written = 0
    for row in frame.to_dict(orient="records"):
        r = {k: _clean(v) for k, v in row.items()}
        ts = r["snapshot_ts"]
        session.execute(
            snap,
            (
                ts.date(), ts, r["bike_id"], r["vehicle_type_id"], r["lat"], r["lon"],
                r["battery_pct"], r["range_km"], bool(r["is_disabled"]), bool(r["is_reserved"]),
                bool(r["is_available_est"]), r["last_reported"],
            ),
        )
        session.execute(
            hist,
            (r["bike_id"], ts, r["battery_pct"], r["range_km"], r["lat"], r["lon"], bool(r["is_available_est"])),
        )
        written += 1
    return written


def _set_consistency(prepared: Any, level: str) -> None:
    try:
        from cassandra import ConsistencyLevel  # type: ignore[import-not-found]

        prepared.consistency_level = getattr(ConsistencyLevel, level)
    except ImportError:  # driver absent (unit tests): keep the textual level
        prepared.consistency_level = level


def connect(hosts: tuple[str, ...], keyspace: str, replication_factor: int) -> SessionLike:  # pragma: no cover
    """Open a driver session and make sure the schema exists (needs a live cluster)."""
    from cassandra.cluster import Cluster  # type: ignore[import-not-found]

    cluster = Cluster(list(hosts), connect_timeout=15)
    session = cluster.connect()
    init_schema(session, keyspace, replication_factor)
    log.info("Connected to Cassandra %s, keyspace %s RF=%s", hosts, keyspace, replication_factor)
    return session
