"""Defensive CPU metrics collector using psutil."""

from __future__ import annotations

import logging

import psutil

from pc_dashboard.models.schemas import CpuMetrics
from pc_dashboard.utils.formatting import clamp_percent

logger = logging.getLogger(__name__)


def collect_cpu_metrics(sample_interval: float = 0.2) -> CpuMetrics:
    """Collect current CPU utilization, core counts, and frequency safely.

    If a sub-metric (like CPU frequency on restricted hardware/VMs) is unavailable,
    the collector still returns the rest of the CPU data.
    """
    try:
        overall = psutil.cpu_percent(interval=sample_interval)
        per_core_raw = psutil.cpu_percent(interval=None, percpu=True)
        per_core = [clamp_percent(value) for value in per_core_raw]
        per_core_clean = [value for value in per_core if value is not None]

        physical_cores = psutil.cpu_count(logical=False)
        logical_cores = psutil.cpu_count(logical=True)

        freq_current: float | None = None
        freq_max: float | None = None
        notes: list[str] = []

        try:
            freq = psutil.cpu_freq()
            if freq is not None:
                freq_current = (
                    round(freq.current, 1) if freq.current and freq.current >= 0 else None
                )
                freq_max = round(freq.max, 1) if freq.max and freq.max > 0 else None
        except (psutil.Error, NotImplementedError, OSError) as exc:
            logger.debug("CPU frequency reading unavailable: %s", exc)
            notes.append("CPU frequency is unavailable on this system.")

        return CpuMetrics(
            status="available",
            message=" ".join(notes) if notes else None,
            usage_percent=clamp_percent(overall),
            per_core_percent=per_core_clean,
            physical_cores=physical_cores if physical_cores and physical_cores > 0 else None,
            logical_cores=logical_cores if logical_cores and logical_cores > 0 else None,
            frequency_mhz=freq_current,
            max_frequency_mhz=freq_max,
        )
    except (psutil.Error, OSError, ValueError) as exc:
        logger.warning("Failed to collect CPU metrics: %s", exc)
        return CpuMetrics(
            status="unavailable",
            message=f"CPU usage reading is currently unavailable: {exc}",
        )
    except Exception as exc:  # pragma: no cover - last-resort safety net
        logger.exception("Unexpected error while collecting CPU metrics")
        return CpuMetrics(
            status="unavailable",
            message=f"CPU usage reading failed unexpectedly: {exc.__class__.__name__}",
        )
