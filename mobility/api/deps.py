"""Shared dependencies (database engine)."""
from __future__ import annotations

from functools import lru_cache

from sqlalchemy import Engine

from mobility import pg_store
from mobility.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    engine = pg_store.make_engine(get_settings().database_url)
    pg_store.init_schema(engine)
    return engine
