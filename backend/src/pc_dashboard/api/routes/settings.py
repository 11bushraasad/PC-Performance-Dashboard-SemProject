"""Runtime settings endpoints (warning thresholds and refresh interval)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from pc_dashboard.api.dependencies import TelemetryDep
from pc_dashboard.models.schemas import RuntimeSettingsResponse, ThresholdUpdateRequest

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get(
    "",
    response_model=RuntimeSettingsResponse,
    summary="Get current thresholds and refresh interval",
)
async def get_settings(telemetry: TelemetryDep) -> RuntimeSettingsResponse:
    """Return active alert thresholds, refresh interval, and history buffer size."""
    return telemetry.get_runtime_settings()


@router.patch(
    "",
    response_model=RuntimeSettingsResponse,
    summary="Update warning thresholds or refresh interval",
)
async def update_settings(
    payload: ThresholdUpdateRequest,
    telemetry: TelemetryDep,
) -> RuntimeSettingsResponse:
    """Partially update runtime thresholds and/or telemetry refresh interval."""
    try:
        return await telemetry.update_runtime_settings(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
