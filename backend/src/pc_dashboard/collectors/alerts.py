"""Performance warning evaluation based on configurable thresholds."""

from __future__ import annotations

from datetime import datetime

from pc_dashboard.models.schemas import (
    CpuMetrics,
    DiskMetrics,
    MemoryMetrics,
    PerformanceWarning,
    ResourceName,
    ThresholdSettings,
)
from pc_dashboard.utils.formatting import utc_now

_RESOURCE_LABELS: dict[ResourceName, str] = {
    "cpu": "CPU",
    "memory": "Memory",
    "disk": "Disk",
}


def _evaluate_resource(
    *,
    resource: ResourceName,
    usage_percent: float | None,
    warning_threshold: float,
    critical_threshold: float,
    evaluated_at: datetime,
) -> PerformanceWarning | None:
    """Evaluate a single resource percentage against warning/critical limits."""
    if usage_percent is None:
        return None

    label = _RESOURCE_LABELS[resource]
    if usage_percent >= critical_threshold:
        return PerformanceWarning(
            resource=resource,
            severity="critical",
            current_percent=usage_percent,
            threshold_percent=critical_threshold,
            message=(
                f"{label} usage is critical at {usage_percent:.1f}% "
                f"(threshold: {critical_threshold:.1f}%)."
            ),
            triggered_at=evaluated_at,
        )

    if usage_percent >= warning_threshold:
        return PerformanceWarning(
            resource=resource,
            severity="warning",
            current_percent=usage_percent,
            threshold_percent=warning_threshold,
            message=(
                f"{label} usage is high at {usage_percent:.1f}% "
                f"(threshold: {warning_threshold:.1f}%)."
            ),
            triggered_at=evaluated_at,
        )

    return None


def evaluate_warnings(
    *,
    cpu: CpuMetrics,
    memory: MemoryMetrics,
    disk: DiskMetrics,
    thresholds: ThresholdSettings,
    evaluated_at: datetime | None = None,
) -> list[PerformanceWarning]:
    """Generate structured warnings for any available metric over its threshold."""
    now = evaluated_at or utc_now()
    warnings: list[PerformanceWarning] = []

    checks: tuple[tuple[ResourceName, float | None, float, float], ...] = (
        (
            "cpu",
            cpu.usage_percent if cpu.status == "available" else None,
            thresholds.cpu_warning_percent,
            thresholds.cpu_critical_percent,
        ),
        (
            "memory",
            memory.usage_percent if memory.status == "available" else None,
            thresholds.memory_warning_percent,
            thresholds.memory_critical_percent,
        ),
        (
            "disk",
            disk.usage_percent if disk.status == "available" else None,
            thresholds.disk_warning_percent,
            thresholds.disk_critical_percent,
        ),
    )

    for resource, usage, warning_limit, critical_limit in checks:
        alert = _evaluate_resource(
            resource=resource,
            usage_percent=usage,
            warning_threshold=warning_limit,
            critical_threshold=critical_limit,
            evaluated_at=now,
        )
        if alert is not None:
            warnings.append(alert)

    return warnings
