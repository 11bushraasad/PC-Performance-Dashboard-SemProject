"""Formatting and defensive conversion utilities."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

BYTES_PER_KB = 1024.0
BYTES_PER_MB = BYTES_PER_KB * 1024.0
BYTES_PER_GB = BYTES_PER_MB * 1024.0


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def bytes_to_gb(value: int | float | None, decimals: int = 2) -> float | None:
    """Convert raw bytes to gigabytes (GiB), rounded cleanly."""
    if value is None or value < 0:
        return None
    return round(float(value) / BYTES_PER_GB, decimals)


def bytes_to_mb(value: int | float | None, decimals: int = 2) -> float | None:
    """Convert raw bytes to megabytes (MiB), rounded cleanly."""
    if value is None or value < 0:
        return None
    return round(float(value) / BYTES_PER_MB, decimals)


def clamp_percent(value: float | None, decimals: int = 1) -> float | None:
    """Clamp a percentage value safely into the [0.0, 100.0] range."""
    if value is None:
        return None
    return round(max(0.0, min(100.0, float(value))), decimals)


def safe_percent(
    used: int | float | None,
    total: int | float | None,
    decimals: int = 1,
) -> float | None:
    """Compute a safe percentage without raising ZeroDivisionError or returning invalid bounds."""
    if used is None or total is None or total <= 0:
        return None
    return clamp_percent((float(used) / float(total)) * 100.0, decimals=decimals)


def format_duration(seconds: float | None) -> str:
    """Format an uptime duration in seconds as a human-readable string."""
    if seconds is None or seconds < 0:
        return "Unavailable"
    whole = int(seconds)
    days, rem = divmod(whole, 86_400)
    hours, rem = divmod(rem, 3_600)
    minutes, secs = divmod(rem, 60)
    parts: list[str] = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    if minutes or hours or days:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)


def get_default_disk_path() -> str:
    """Return the OS-appropriate primary disk root path (e.g., 'C:\\' on Windows)."""
    if os.name == "nt":
        system_drive = os.environ.get("SystemDrive", "C:")
        return f"{system_drive}\\" if not system_drive.endswith("\\") else system_drive
    return str(Path("/"))
