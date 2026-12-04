"""REST endpoints consumed by the dashboard."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Engine

from mobility import queries
from mobility.api import schemas
from mobility.api.deps import get_engine
from mobility.queries import VehicleFilter

router = APIRouter(prefix="/api/v1", tags=["mobility"])

EngineDep = Annotated[Engine, Depends(get_engine)]


def vehicle_filter(
    battery_min: Annotated[float | None, Query(ge=0, le=100, description="Battery >= (%)")] = None,
    battery_max: Annotated[float | None, Query(ge=0, le=100, description="Battery < (%)")] = None,
    range_min: Annotated[float | None, Query(ge=0, description="Range >= (km)")] = None,
    range_max: Annotated[float | None, Query(ge=0, description="Range <= (km)")] = None,
    available: Annotated[bool | None, Query(description="Estimated availability")] = None,
    vehicle_type: Annotated[str | None, Query(max_length=64)] = None,
) -> VehicleFilter:
    if battery_min is not None and battery_max is not None and battery_min > battery_max:
        raise HTTPException(status_code=422, detail="battery_min must be <= battery_max")
    if range_min is not None and range_max is not None and range_min > range_max:
        raise HTTPException(status_code=422, detail="range_min must be <= range_max")
    return VehicleFilter(battery_min, battery_max, range_min, range_max, available, vehicle_type)


FilterDep = Annotated[VehicleFilter, Depends(vehicle_filter)]


@router.get("/kpis", response_model=schemas.Kpis, summary="Fleet KPIs for the current snapshot")
def get_kpis(engine: EngineDep, f: FilterDep) -> dict:
    return queries.kpis(engine, f)


@router.get("/vehicles", response_model=schemas.VehicleList, summary="Filtered vehicles for the map")
def get_vehicles(
    engine: EngineDep,
    f: FilterDep,
    limit: Annotated[int, Query(ge=1, le=10000)] = 6000,
) -> dict:
    items = queries.list_vehicles(engine, f, limit)
    return {"count": len(items), "items": items}


@router.get("/vehicles/{bike_id}", response_model=schemas.Vehicle, summary="One vehicle detail")
def get_vehicle(engine: EngineDep, bike_id: str) -> dict:
    vehicle = queries.get_vehicle(engine, bike_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


@router.get("/vehicle-types", response_model=list[str], summary="Known vehicle types")
def get_vehicle_types(engine: EngineDep) -> list[str]:
    return queries.vehicle_types(engine)


@router.get("/stats/battery-distribution", response_model=list[schemas.Bucket])
def get_battery_distribution(engine: EngineDep, f: FilterDep) -> list[dict]:
    return queries.battery_distribution(engine, f)


@router.get("/stats/range-distribution", response_model=list[schemas.Bucket])
def get_range_distribution(engine: EngineDep, f: FilterDep) -> list[dict]:
    return queries.range_distribution(engine, f)


@router.get("/stats/status", response_model=list[schemas.StatusCount])
def get_status(engine: EngineDep, f: FilterDep) -> list[dict]:
    return queries.status_breakdown(engine, f)


@router.get("/timeseries", response_model=list[schemas.TimePoint], summary="Snapshot aggregates over time")
def get_timeseries(
    engine: EngineDep,
    start: Annotated[datetime | None, Query(description="ISO 8601 start")] = None,
    end: Annotated[datetime | None, Query(description="ISO 8601 end")] = None,
) -> list[dict]:
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=422, detail="start must be <= end")
    return queries.timeseries(engine, start, end)


@router.get("/weather/latest", response_model=schemas.Weather)
def get_latest_weather(engine: EngineDep) -> dict:
    weather = queries.latest_weather(engine)
    if weather is None:
        raise HTTPException(status_code=404, detail="No weather observation yet")
    return weather


@router.get("/ingestion/latest", response_model=schemas.IngestionInfo)
def get_latest_ingestion(engine: EngineDep) -> dict:
    run = queries.last_ingestion(engine)
    if run is None:
        raise HTTPException(status_code=404, detail="No ingestion yet")
    return run
