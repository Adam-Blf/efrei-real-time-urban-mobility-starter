"""Pydantic response models (OpenAPI documentation)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str
    version: str
    database: str


class IngestionInfo(BaseModel):
    snapshot_ts: datetime
    status: str
    vehicles: int
    duration_s: float
    error: str | None = None


class Kpis(BaseModel):
    total: int
    available: int = Field(description="Estimated: not disabled and not reserved")
    disabled: int
    reserved: int
    critical: int = Field(description="Battery below 20 %")
    low: int = Field(description="Battery from 20 % to below 40 %")
    avg_battery: float | None
    avg_range_km: float | None
    snapshot_ts: datetime | None
    last_ingestion: IngestionInfo | None


class Vehicle(BaseModel):
    bike_id: str
    snapshot_ts: datetime
    vehicle_type_id: str
    lat: float
    lon: float
    battery_pct: float | None
    range_km: float | None
    is_disabled: bool
    is_reserved: bool
    is_available_est: bool
    last_reported: datetime | None
    battery_level: str


class VehicleList(BaseModel):
    count: int
    items: list[Vehicle]


class Bucket(BaseModel):
    bucket: str
    count: int


class StatusCount(BaseModel):
    status: str
    count: int


class TimePoint(BaseModel):
    snapshot_ts: datetime
    total: int
    available: int
    disabled: int
    reserved: int
    critical: int
    low: int
    avg_battery: float | None
    avg_range_km: float | None
    temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_kmh: float | None


class Weather(BaseModel):
    snapshot_ts: datetime
    observed_at: datetime | None
    temperature_c: float | None
    humidity_pct: float | None
    precipitation_mm: float | None
    wind_kmh: float | None
