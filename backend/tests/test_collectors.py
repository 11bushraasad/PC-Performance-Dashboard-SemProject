"""Tests for system metric collectors including defensive unavailable states."""

from __future__ import annotations

import psutil
import pytest

from pc_dashboard.collectors import (
    collect_battery_metrics,
    collect_cpu_metrics,
    collect_disk_metrics,
    collect_memory_metrics,
    collect_system_info,
)


def test_collect_cpu_metrics_happy_path() -> None:
    metrics = collect_cpu_metrics(sample_interval=0.05)
    assert metrics.status == "available"
    assert metrics.usage_percent is not None
    assert 0.0 <= metrics.usage_percent <= 100.0
    assert metrics.unit == "%"


def test_collect_cpu_metrics_handles_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args, **_kwargs):
        raise psutil.AccessDenied()

    monkeypatch.setattr(psutil, "cpu_percent", boom)
    metrics = collect_cpu_metrics(sample_interval=0.0)
    assert metrics.status == "unavailable"
    assert metrics.usage_percent is None
    assert metrics.message is not None


def test_collect_cpu_metrics_survives_missing_frequency(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_freq():
        raise NotImplementedError("unsupported")

    monkeypatch.setattr(psutil, "cpu_freq", no_freq)
    metrics = collect_cpu_metrics(sample_interval=0.0)
    assert metrics.status == "available"
    assert metrics.frequency_mhz is None
    assert metrics.message is not None


def test_collect_memory_metrics_happy_and_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    happy = collect_memory_metrics()
    assert happy.status == "available"
    assert happy.total_gb is not None and happy.total_gb > 0
    assert happy.usage_percent is not None

    def boom():
        raise OSError("memory probe failed")

    monkeypatch.setattr(psutil, "virtual_memory", boom)
    failed = collect_memory_metrics()
    assert failed.status == "unavailable"
    assert failed.message is not None


def test_collect_disk_metrics_handles_invalid_path() -> None:
    missing = collect_disk_metrics(primary_path="Z:\\__nonexistent_mount__\\")
    assert missing.status == "unavailable"
    assert missing.message is not None


def test_collect_battery_metrics_handles_missing_sensor(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(psutil, "sensors_battery", lambda: None)
    battery = collect_battery_metrics()
    assert battery.status == "unavailable"
    assert battery.message is not None


def test_collect_system_info() -> None:
    info = collect_system_info()
    assert info.status == "available"
    assert info.os_name is not None
    assert info.python_version is not None
