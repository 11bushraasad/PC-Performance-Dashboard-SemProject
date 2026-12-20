"""Shared FastAPI dependency helpers for accessing app-scoped services."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from pc_dashboard.config import Settings
from pc_dashboard.services import AdvisoryScraperService, TelemetryService


def get_app_settings(request: Request) -> Settings:
    """Return the application Settings instance from app state."""
    return request.app.state.settings


def get_telemetry_service(request: Request) -> TelemetryService:
    """Return the shared TelemetryService instance from app state."""
    return request.app.state.telemetry_service


def get_scraper_service(request: Request) -> AdvisoryScraperService:
    """Return the shared AdvisoryScraperService instance from app state."""
    return request.app.state.scraper_service


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
TelemetryDep = Annotated[TelemetryService, Depends(get_telemetry_service)]
ScraperDep = Annotated[AdvisoryScraperService, Depends(get_scraper_service)]
