"""Runtime configuration read from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: _env("DATABASE_URL", "sqlite:///./mobility.db")
    )
    cassandra_hosts: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            h.strip() for h in _env("CASSANDRA_HOSTS", "").split(",") if h.strip()
        )
    )
    cassandra_keyspace: str = field(
        default_factory=lambda: _env("CASSANDRA_KEYSPACE", "mobility")
    )
    cassandra_replication_factor: int = field(
        default_factory=lambda: int(_env("CASSANDRA_RF", "3"))
    )
    cassandra_write_consistency: str = field(
        default_factory=lambda: _env("CASSANDRA_WRITE_CL", "QUORUM")
    )
    weather_latitude: float = field(
        default_factory=lambda: float(_env("WEATHER_LATITUDE", "48.8566"))
    )
    weather_longitude: float = field(
        default_factory=lambda: float(_env("WEATHER_LONGITUDE", "2.3522"))
    )
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip()
            for o in _env("CORS_ORIGINS", "http://localhost:5173").split(",")
            if o.strip()
        )
    )
    app_version: str = field(default_factory=lambda: _env("APP_VERSION", "dev"))


def get_settings() -> Settings:
    return Settings()
