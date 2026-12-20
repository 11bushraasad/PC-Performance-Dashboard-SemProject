"""Tests for threshold-based performance warning evaluation."""

from __future__ import annotations

from pc_dashboard.collectors import evaluate_warnings
from pc_dashboard.models.schemas import (
    CpuMetrics,
    DiskMetrics,
    MemoryMetrics,
    ThresholdSettings,
)


def _thresholds() -> ThresholdSettings:
    return ThresholdSettings(
        cpu_warning_percent=80.0,
        cpu_critical_percent=95.0,
        memory_warning_percent=75.0,
        memory_critical_percent=90.0,
        disk_warning_percent=85.0,
        disk_critical_percent=95.0,
    )


def test_no_warnings_when_below_thresholds() -> None:
    warnings = evaluate_warnings(
        cpu=CpuMetrics(status="available", usage_percent=30.0),
        memory=MemoryMetrics(status="available", usage_percent=50.0),
        disk=DiskMetrics(status="available", primary_mount="C:\\", usage_percent=60.0),
        thresholds=_thresholds(),
    )
    assert warnings == []


def test_warning_and_critical_alerts() -> None:
    warnings = evaluate_warnings(
        cpu=CpuMetrics(status="available", usage_percent=82.5),
        memory=MemoryMetrics(status="available", usage_percent=93.0),
        disk=DiskMetrics(status="unavailable", primary_mount="C:\\", message="offline"),
        thresholds=_thresholds(),
    )
    by_resource = {w.resource: w for w in warnings}
    assert set(by_resource.keys()) == {"cpu", "memory"}
    assert by_resource["cpu"].severity == "warning"
    assert by_resource["memory"].severity == "critical"
