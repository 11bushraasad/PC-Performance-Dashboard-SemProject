"""Defensive system information and battery status collector."""

from __future__ import annotations

import logging
import platform
import socket
import time
from datetime import UTC, datetime

import psutil

from pc_dashboard.models.schemas import BatteryMetrics, SystemInfo
from pc_dashboard.utils.formatting import clamp_percent, format_duration

logger = logging.getLogger(__name__)


def collect_battery_metrics() -> BatteryMetrics:
    """Collect battery status when available (gracefully unavailable on desktops)."""
    try:
        battery = psutil.sensors_battery()
    except (AttributeError, NotImplementedError, psutil.Error, OSError) as exc:
        logger.debug("Battery sensor unavailable: %s", exc)
        return BatteryMetrics(
            status="unavailable",
            message="Battery sensor is not available on this device.",
        )

    if battery is None:
        return BatteryMetrics(
            status="unavailable",
            message="No battery detected on this system.",
        )

    # psutil uses negative values when battery time remaining is unknown/unlimited.
    seconds_left: int | None = None
    if isinstance(battery.secsleft, (int, float)) and battery.secsleft >= 0:
        seconds_left = int(battery.secsleft)

    return BatteryMetrics(
        status="available",
        percent=clamp_percent(battery.percent),
        power_plugged=bool(battery.power_plugged),
        seconds_left=seconds_left,
    )


def collect_system_info() -> SystemInfo:
    """Collect local OS metadata, host name, uptime, and optional battery info."""
    try:
        boot_timestamp: float | None = None
        boot_time: datetime | None = None
        uptime_seconds: float | None = None

        try:
            boot_timestamp = psutil.boot_time()
            boot_time = datetime.fromtimestamp(boot_timestamp, tz=UTC)
            uptime_seconds = max(0.0, time.time() - boot_timestamp)
        except (psutil.Error, OSError, OverflowError, ValueError) as exc:
            logger.debug("Boot time reading unavailable: %s", exc)

        return SystemInfo(
            status="available",
            hostname=socket.gethostname() or None,
            os_name=platform.system() or None,
            os_version=platform.version() or None,
            architecture=platform.machine() or None,
            processor=platform.processor() or None,
            python_version=platform.python_version(),
            boot_time=boot_time,
            uptime_seconds=round(uptime_seconds, 1) if uptime_seconds is not None else None,
            uptime_human=format_duration(uptime_seconds),
            battery=collect_battery_metrics(),
        )
    except Exception as exc:  # pragma: no cover - last-resort safety net
        logger.warning("Failed to collect system info: %s", exc)
        return SystemInfo(
            status="unavailable",
            message=f"System information is currently unavailable: {exc}",
        )
