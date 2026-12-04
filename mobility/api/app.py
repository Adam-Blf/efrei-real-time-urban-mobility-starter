"""FastAPI application: health checks, metrics, error handling, routes."""
from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine, text

from mobility.api import metrics
from mobility.api.deps import get_engine
from mobility.api.routes import router
from mobility.api.schemas import Health
from mobility.config import get_settings

log = logging.getLogger("mobility.api")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Real-Time Urban Mobility Intelligence API",
        version=settings.app_version,
        description="Dott Paris vehicles enriched with Open-Meteo weather. "
        "Availability is an estimate (not disabled and not reserved).",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("Unhandled error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    @app.get("/health", response_model=Health, tags=["ops"], summary="Liveness and database check")
    @app.get("/api/health", response_model=Health, tags=["ops"], include_in_schema=False)
    def health(engine: Engine = Depends(get_engine)) -> JSONResponse:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db = "up"
        except Exception as exc:  # noqa: BLE001
            log.warning("Database check failed: %s", exc)
            db = "down"
        body = {"status": "ok" if db == "up" else "degraded", "version": settings.app_version, "database": db}
        return JSONResponse(status_code=200 if db == "up" else 503, content=body)

    @app.get("/livez", tags=["ops"], summary="Process liveness (no dependency)")
    def livez() -> dict:
        return {"status": "alive"}

    app.include_router(router)
    metrics.install(app, get_engine)
    return app


app = create_app()
