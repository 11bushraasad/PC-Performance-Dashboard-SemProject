"""System performance metrics REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from pc_dashboard.api.dependencies import TelemetryDep
from pc_dashboard.models.schemas import (
    CpuMetrics,
    DiskMetrics,
    MemoryMetrics,
    MetricsHistoryPoint,
    MetricsSnapshot,
    PerformanceWarning,
    SystemInfo,
)

router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("", response_model=MetricsSnapshot, summary="Get latest combined metrics snapshot")
async def get_metrics(
    telemetry: TelemetryDep,
    refresh: bool = Query(
        default=False,
        description="Force an immediate new reading instead of returning the latest cached sample.",
    ),
) -> MetricsSnapshot:
    """Return CPU, memory, disk, system info, and active warnings in one payload."""
    return await telemetry.get_latest_snapshot(force_refresh=refresh)


@router.get("/cpu", response_model=CpuMetrics, summary="Get latest CPU metrics")
async def get_cpu_metrics(telemetry: TelemetryDep) -> CpuMetrics:
    """Return current CPU usage percentage, per-core readings, cores, and frequency."""
    snapshot = await telemetry.get_latest_snapshot()
    return snapshot.cpu


@router.get("/memory", response_model=MemoryMetrics, summary="Get latest memory metrics")
async def get_memory_metrics(telemetry: TelemetryDep) -> MemoryMetrics:
    """Return RAM and swap statistics with bytes, GB, and percentage values."""
    snapshot = await telemetry.get_latest_snapshot()
    return snapshot.memory


@router.get("/disk", response_model=DiskMetrics, summary="Get latest disk metrics")
async def get_disk_metrics(telemetry: TelemetryDep) -> DiskMetrics:
    """Return primary disk usage and accessible partition details."""
    snapshot = await telemetry.get_latest_snapshot()
    return snapshot.disk


@router.get("/system", response_model=SystemInfo, summary="Get basic system information")
async def get_system_info(telemetry: TelemetryDep) -> SystemInfo:
    """Return OS details, hostname, uptime, and optional battery status."""
    snapshot = await telemetry.get_latest_snapshot()
    return snapshot.system


@router.get(
    "/warnings",
    response_model=list[PerformanceWarning],
    summary="Get active performance threshold warnings",
)
async def get_warnings(telemetry: TelemetryDep) -> list[PerformanceWarning]:
    """Return any currently active warning or critical resource alerts."""
    snapshot = await telemetry.get_latest_snapshot()
    return snapshot.warnings


@router.get(
    "/history",
    response_model=list[MetricsHistoryPoint],
    summary="Get recent CPU, memory, and disk history points",
)
async def get_metrics_history(
    telemetry: TelemetryDep,
    limit: int = Query(
        default=60,
        ge=1,
        le=3600,
        description="Maximum number of most recent points to return.",
    ),
) -> list[MetricsHistoryPoint]:
    """Return compact time-series readings ordered from oldest to newest."""
    return await telemetry.get_history(limit=limit)
