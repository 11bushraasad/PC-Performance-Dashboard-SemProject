"""FastAPI application factory and entry point for the PC Performance Dashboard backend."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pc_dashboard.api.routes import api_v1_router, ws_router
from pc_dashboard.config import Settings, get_settings
from pc_dashboard.logging_config import configure_logging
from pc_dashboard.models.schemas import ErrorResponse
from pc_dashboard.services import AdvisoryScraperService, TelemetryService
from pc_dashboard.utils.formatting import utc_now

logger = logging.getLogger(__name__)


def _build_lifespan(settings: Settings, *, start_collector: bool = True):
    """Create the async lifespan context manager for startup and graceful shutdown."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.log_level)
        telemetry = TelemetryService(settings)
        scraper = AdvisoryScraperService(settings)

        app.state.settings = settings
        app.state.telemetry_service = telemetry
        app.state.scraper_service = scraper

        if start_collector:
            await telemetry.start()
        logger.info("%s v%s started.", settings.app_name, settings.app_version)

        try:
            yield
        finally:
            await telemetry.stop()
            await scraper.close()
            logger.info("%s stopped cleanly.", settings.app_name)

    return lifespan


def create_app(
    settings: Settings | None = None,
    *,
    start_collector: bool = True,
) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "Local-first PC Performance Dashboard REST and WebSocket API. "
            "Collects CPU, memory, disk, and system metrics asynchronously with "
            "defensive error handling, configurable alerts, and read-only web-scraped "
            "reference advisories."
        ),
        lifespan=_build_lifespan(resolved_settings, start_collector=start_collector),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Allow the partner's frontend (React/Vite, HTML/JS, Electron, etc.) to connect seamlessly.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        body = ErrorResponse(
            error="http_error",
            detail=str(exc.detail),
            timestamp=utc_now(),
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump(mode="json"))

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        body = ErrorResponse(
            error="validation_error",
            detail=str(exc.errors()),
            timestamp=utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=body.model_dump(mode="json"),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        body = ErrorResponse(
            error="internal_server_error",
            detail="An unexpected server error occurred. Check backend logs for details.",
            timestamp=utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(mode="json"),
        )

    @app.get("/", tags=["Root"], summary="API entry point and discovery links")
    async def root() -> dict[str, object]:
        return {
            "service": resolved_settings.app_name,
            "version": resolved_settings.app_version,
            "docs": "/docs",
            "health": "/api/v1/health",
            "metrics": "/api/v1/metrics",
            "history": "/api/v1/metrics/history",
            "settings": "/api/v1/settings",
            "advisories": "/api/v1/advisories",
            "websocket": "/ws/metrics",
        }

    app.include_router(api_v1_router)
    app.include_router(ws_router)
    return app


app = create_app()


def main() -> None:
    """Run the backend using Uvicorn."""
    settings = get_settings()
    uvicorn.run(
        "pc_dashboard.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
