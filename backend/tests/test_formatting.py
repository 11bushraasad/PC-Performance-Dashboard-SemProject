"""Unit tests for formatting and defensive math helpers."""

from __future__ import annotations

from pc_dashboard.utils import (
    bytes_to_gb,
    bytes_to_mb,
    clamp_percent,
    format_duration,
    safe_percent,
)


def test_bytes_conversions() -> None:
    gib = 1024**3
    mib = 1024**2
    assert bytes_to_gb(4 * gib) == 4.0
    assert bytes_to_mb(512 * mib) == 512.0
    assert bytes_to_gb(-1) is None
    assert bytes_to_gb(None) is None
    assert bytes_to_mb(-5) is None


def test_clamp_percent() -> None:
    assert clamp_percent(42.56) == 42.6
    assert clamp_percent(-10.0) == 0.0
    assert clamp_percent(150.0) == 100.0
    assert clamp_percent(None) is None


def test_safe_percent_guards_division_by_zero() -> None:
    assert safe_percent(50, 200) == 25.0
    assert safe_percent(10, 0) is None
    assert safe_percent(10, -5) is None
    assert safe_percent(None, 100) is None


def test_format_duration() -> None:
    assert format_duration(None) == "Unavailable"
    assert format_duration(-1) == "Unavailable"
    assert format_duration(45) == "45s"
    assert format_duration(3661) == "1h 1m 1s"
    assert format_duration(90061) == "1d 1h 1m 1s"
