"""FastAPI application factory and health/readiness endpoints."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from mediflow.platform.config import Settings, get_settings
from mediflow.platform.db import check_db_health, create_engine
from mediflow.platform.logging import configure_logging
from mediflow_api.exceptions import register_exception_handlers
from mediflow_api.middleware import RequestIDMiddleware
from mediflow_api.routers.v1 import router as v1_router

logger = structlog.get_logger(__name__)


class HealthResponse(BaseModel):
    """Liveness probe response."""

    status: str
    service: str
    version: str


class ReadinessResponse(BaseModel):
    """Readiness probe response with dependency checks."""

    status: str
    postgres: str
    redis: str


async def _check_redis_health(redis_url: str) -> bool:
    client = aioredis.from_url(redis_url)
    try:
        pong = await client.ping()
        return bool(pong)
    except Exception:
        return False
    finally:
        await client.aclose()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure the FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(log_level=cfg.log_level, log_json=cfg.log_json)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(cfg.database_url, echo=cfg.debug)
        application.state.db_engine = engine
        logger.info("api_startup", env=cfg.app_env, version=cfg.app_version)
        try:
            yield
        finally:
            await engine.dispose()
            logger.info("api_shutdown")

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        debug=cfg.debug,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        """Liveness probe: returns OK when the API process is running."""
        return HealthResponse(
            status="ok",
            service="api",
            version=cfg.app_version,
        )

    @app.get("/ready", response_model=ReadinessResponse, tags=["system"])
    async def ready(request: Request) -> JSONResponse:
        """Readiness probe: checks PostgreSQL and Redis connectivity."""
        engine = getattr(request.app.state, "db_engine", None)
        db_ok = await check_db_health(engine) if engine is not None else False
        redis_ok = await _check_redis_health(cfg.redis_url)

        overall_ok = db_ok and redis_ok
        payload = ReadinessResponse(
            status="ok" if overall_ok else "degraded",
            postgres="ok" if db_ok else "unavailable",
            redis="ok" if redis_ok else "unavailable",
        )
        return JSONResponse(
            status_code=status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )

    app.include_router(v1_router)
    return app


app = create_app()
