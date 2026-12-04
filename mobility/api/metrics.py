"""Prometheus metrics: request count, latency, errors, data freshness."""
from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from sqlalchemy import Engine

from mobility import queries

EXCLUDED = {"/metrics", "/livez"}


def install(app: FastAPI, engine_provider) -> None:
    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total", "HTTP requests", ["method", "handler", "status"], registry=registry
    )
    latency = Histogram(
        "http_request_duration_seconds", "HTTP request latency", ["method", "handler"], registry=registry
    )
    data_age = Gauge(
        "mobility_last_ingestion_age_seconds", "Seconds since the last ingestion run", registry=registry
    )
    last_vehicles = Gauge("mobility_last_ingestion_vehicles", "Vehicles in the last ingestion", registry=registry)
    last_ok = Gauge("mobility_last_ingestion_success", "1 if the last ingestion succeeded", registry=registry)

    @app.middleware("http")
    async def measure(request: Request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            handler = getattr(route, "path", None) or "unmatched"
            if handler not in EXCLUDED:
                requests_total.labels(request.method, handler, str(status)).inc()
                latency.labels(request.method, handler).observe(time.perf_counter() - start)

    @app.get("/metrics", include_in_schema=False)
    def metrics(request: Request) -> Response:
        engine: Engine = request.app.dependency_overrides.get(engine_provider, engine_provider)()
        try:
            run = queries.last_ingestion(engine)
        except Exception:  # noqa: BLE001 - metrics must never fail
            run = None
        if run:
            ts = run["snapshot_ts"]
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            data_age.set((datetime.now(timezone.utc) - ts).total_seconds())
            last_vehicles.set(run["vehicles"])
            last_ok.set(1 if run["status"] == "success" else 0)
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
