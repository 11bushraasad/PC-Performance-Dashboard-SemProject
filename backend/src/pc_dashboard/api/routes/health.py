"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from pc_dashboard.api.dependencies import SettingsDep, TelemetryDep
from pc_dashboard.models.schemas import HealthResponse
from pc_dashboard.utils.formatting import utc_now

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check backend health")
async def check_health(
    settings: SettingsDep,
    telemetry: TelemetryDep,
) -> HealthResponse:
    """Return service status, collector state, and runtime telemetry counters."""
    status = "ok" if telemetry.is_running or settings.environment == "testing" else "degraded"
    return HealthResponse(
        status=status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=utc_now(),
        collector_running=telemetry.is_running,
        samples_collected=telemetry.samples_collected,
        last_sample_at=telemetry.last_sample_at,
        active_ws_clients=telemetry.subscriber_count,
        local_only_telemetry=True,
    )
