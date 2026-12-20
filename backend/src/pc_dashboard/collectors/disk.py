"""Defensive disk usage and partition collector using psutil."""

from __future__ import annotations

import logging

import psutil

from pc_dashboard.models.schemas import DiskMetrics, DiskPartitionMetrics
from pc_dashboard.utils.formatting import (
    bytes_to_gb,
    clamp_percent,
    get_default_disk_path,
    safe_percent,
)

logger = logging.getLogger(__name__)


def _collect_single_partition(
    device: str,
    mountpoint: str,
    filesystem: str | None,
) -> DiskPartitionMetrics:
    """Safely read disk space statistics for a single mount point."""
    try:
        usage = psutil.disk_usage(mountpoint)
        pct = clamp_percent(usage.percent)
        if pct is None:
            pct = safe_percent(usage.used, usage.total)
        return DiskPartitionMetrics(
            device=device,
            mountpoint=mountpoint,
            filesystem=filesystem or None,
            status="available",
            total_bytes=int(usage.total),
            used_bytes=int(usage.used),
            free_bytes=int(usage.free),
            total_gb=bytes_to_gb(usage.total),
            used_gb=bytes_to_gb(usage.used),
            free_gb=bytes_to_gb(usage.free),
            usage_percent=pct,
        )
    except (PermissionError, FileNotFoundError, psutil.Error, OSError) as exc:
        logger.debug("Skipping unreadable disk partition %s: %s", mountpoint, exc)
        return DiskPartitionMetrics(
            device=device,
            mountpoint=mountpoint,
            filesystem=filesystem or None,
            status="unavailable",
            message=f"Disk partition is unavailable: {exc}",
        )


def collect_disk_metrics(primary_path: str | None = None) -> DiskMetrics:
    """Collect primary disk usage and per-partition statistics safely."""
    mount = (primary_path or "").strip() or get_default_disk_path()
    partitions: list[DiskPartitionMetrics] = []

    try:
        raw_partitions = psutil.disk_partitions(all=False)
        for part in raw_partitions:
            # Skip optical drives or empty Windows CD-ROM mounts defensively
            if "cdrom" in (part.opts or "").lower() or not part.fstype:
                continue
            partitions.append(
                _collect_single_partition(
                    device=part.device,
                    mountpoint=part.mountpoint,
                    filesystem=part.fstype,
                )
            )
    except (psutil.Error, OSError) as exc:
        logger.warning("Failed to list disk partitions: %s", exc)

    try:
        usage = psutil.disk_usage(mount)
        pct = clamp_percent(usage.percent)
        if pct is None:
            pct = safe_percent(usage.used, usage.total)
        return DiskMetrics(
            status="available",
            primary_mount=mount,
            total_bytes=int(usage.total),
            used_bytes=int(usage.used),
            free_bytes=int(usage.free),
            total_gb=bytes_to_gb(usage.total),
            used_gb=bytes_to_gb(usage.used),
            free_gb=bytes_to_gb(usage.free),
            usage_percent=pct,
            partitions=partitions,
        )
    except (PermissionError, FileNotFoundError, psutil.Error, OSError, ValueError) as exc:
        logger.warning("Failed to collect primary disk metrics for %s: %s", mount, exc)
        return DiskMetrics(
            status="unavailable",
            message=f"Disk reading for '{mount}' is currently unavailable: {exc}",
            primary_mount=mount,
            partitions=partitions,
        )
    except Exception as exc:  # pragma: no cover - last-resort safety net
        logger.exception("Unexpected error while collecting disk metrics")
        return DiskMetrics(
            status="unavailable",
            message=f"Disk reading failed unexpectedly: {exc.__class__.__name__}",
            primary_mount=mount,
            partitions=partitions,
        )
