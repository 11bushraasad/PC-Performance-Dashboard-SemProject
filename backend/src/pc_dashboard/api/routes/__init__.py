"""API route registrations."""

from fastapi import APIRouter

from pc_dashboard.api.routes import advisories, health, metrics, settings, ws

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(advisories.router)

ws_router = ws.router

__all__ = ["api_v1_router", "ws_router"]
