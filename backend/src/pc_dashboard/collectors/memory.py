"""Defensive memory (RAM and swap) metrics collector using psutil."""

from __future__ import annotations

import logging

import psutil

from pc_dashboard.models.schemas import MemoryMetrics
from pc_dashboard.utils.formatting import bytes_to_gb, clamp_percent, safe_percent

logger = logging.getLogger(__name__)


def collect_memory_metrics() -> MemoryMetrics:
    """Collect RAM and optional swap statistics safely."""
    try:
        virtual = psutil.virtual_memory()
        usage_pct = clamp_percent(virtual.percent)
        if usage_pct is None:
            usage_pct = safe_percent(virtual.used, virtual.total)

        swap_total_gb: float | None = None
        swap_used_gb: float | None = None
        swap_percent: float | None = None
        notes: list[str] = []

        try:
            swap = psutil.swap_memory()
            swap_total_gb = bytes_to_gb(swap.total)
            swap_used_gb = bytes_to_gb(swap.used)
            swap_percent = clamp_percent(swap.percent)
        except (psutil.Error, OSError, RuntimeError) as exc:
            logger.debug("Swap memory reading unavailable: %s", exc)
            notes.append("Swap memory reading is unavailable.")

        return MemoryMetrics(
            status="available",
            message=" ".join(notes) if notes else None,
            total_bytes=int(virtual.total),
            used_bytes=int(virtual.used),
            available_bytes=int(virtual.available),
            total_gb=bytes_to_gb(virtual.total),
            used_gb=bytes_to_gb(virtual.used),
            available_gb=bytes_to_gb(virtual.available),
            usage_percent=usage_pct,
            swap_total_gb=swap_total_gb,
            swap_used_gb=swap_used_gb,
            swap_percent=swap_percent,
        )
    except (psutil.Error, OSError, ValueError) as exc:
        logger.warning("Failed to collect memory metrics: %s", exc)
        return MemoryMetrics(
            status="unavailable",
            message=f"Memory reading is currently unavailable: {exc}",
        )
    except Exception as exc:  # pragma: no cover - last-resort safety net
        logger.exception("Unexpected error while collecting memory metrics")
        return MemoryMetrics(
            status="unavailable",
            message=f"Memory reading failed unexpectedly: {exc.__class__.__name__}",
        )
