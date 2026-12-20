"""Async telemetry collector service with background sampling and history buffer."""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from datetime import datetime

from pc_dashboard.collectors import (
    collect_cpu_metrics,
    collect_disk_metrics,
    collect_memory_metrics,
    collect_system_info,
    evaluate_warnings,
)
from pc_dashboard.config import Settings
from pc_dashboard.models.schemas import (
    MetricsHistoryPoint,
    MetricsSnapshot,
    RuntimeSettingsResponse,
    ThresholdSettings,
    ThresholdUpdateRequest,
)
from pc_dashboard.utils.formatting import utc_now

logger = logging.getLogger(__name__)


class TelemetryService:
    """Coordinates periodic async sampling, caching, history, and runtime settings."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._refresh_interval: float = settings.refresh_interval_seconds
        self._thresholds = ThresholdSettings(
            cpu_warning_percent=settings.cpu_warning_percent,
            cpu_critical_percent=settings.cpu_critical_percent,
            memory_warning_percent=settings.memory_warning_percent,
            memory_critical_percent=settings.memory_critical_percent,
            disk_warning_percent=settings.disk_warning_percent,
            disk_critical_percent=settings.disk_critical_percent,
        )
        self._history: deque[MetricsHistoryPoint] = deque(maxlen=settings.history_max_items)
        self._latest_snapshot: MetricsSnapshot | None = None
        self._samples_collected: int = 0
        self._last_sample_at: datetime | None = None
        self._lock = asyncio.Lock()
        self._stop_event = asyncio.Event()
        self._task: asyncio.Task[None] | None = None
        self._subscribers: set[asyncio.Queue[MetricsSnapshot]] = set()

    @property
    def is_running(self) -> bool:
        """Return True when the background collector task is active."""
        return self._task is not None and not self._task.done()

    @property
    def samples_collected(self) -> int:
        return self._samples_collected

    @property
    def last_sample_at(self) -> datetime | None:
        return self._last_sample_at

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)

    def get_runtime_settings(self) -> RuntimeSettingsResponse:
        """Return current thresholds, refresh interval, and history cap."""
        return RuntimeSettingsResponse(
            refresh_interval_seconds=self._refresh_interval,
            thresholds=self._thresholds.model_copy(),
            history_max_items=self._settings.history_max_items,
        )

    async def update_runtime_settings(
        self, payload: ThresholdUpdateRequest
    ) -> RuntimeSettingsResponse:
        """Validate and apply runtime threshold and refresh interval updates."""
        async with self._lock:
            merged = self._thresholds.model_dump()
            for field_name in merged:
                new_value = getattr(payload, field_name)
                if new_value is not None:
                    merged[field_name] = new_value
            validated = ThresholdSettings(**merged)
            self._thresholds = validated

            if payload.refresh_interval_seconds is not None:
                self._refresh_interval = payload.refresh_interval_seconds

            # Immediately re-evaluate warnings on the latest cached snapshot
            if self._latest_snapshot is not None:
                updated_warnings = evaluate_warnings(
                    cpu=self._latest_snapshot.cpu,
                    memory=self._latest_snapshot.memory,
                    disk=self._latest_snapshot.disk,
                    thresholds=self._thresholds,
                    evaluated_at=utc_now(),
                )
                self._latest_snapshot = self._latest_snapshot.model_copy(
                    update={
                        "warnings": updated_warnings,
                        "refresh_interval_seconds": self._refresh_interval,
                    }
                )

        return self.get_runtime_settings()

    async def collect_once(self) -> MetricsSnapshot:
        """Collect all system metrics concurrently without blocking the event loop."""
        cpu_task = asyncio.to_thread(collect_cpu_metrics, 0.2)
        mem_task = asyncio.to_thread(collect_memory_metrics)
        disk_task = asyncio.to_thread(collect_disk_metrics, self._settings.disk_mount_path)
        sys_task = asyncio.to_thread(collect_system_info)

        cpu, memory, disk, system = await asyncio.gather(
            cpu_task, mem_task, disk_task, sys_task
        )

        timestamp = utc_now()
        async with self._lock:
            thresholds = self._thresholds.model_copy()
            refresh_interval = self._refresh_interval
            warnings = evaluate_warnings(
                cpu=cpu,
                memory=memory,
                disk=disk,
                thresholds=thresholds,
                evaluated_at=timestamp,
            )
            snapshot = MetricsSnapshot(
                timestamp=timestamp,
                refresh_interval_seconds=refresh_interval,
                cpu=cpu,
                memory=memory,
                disk=disk,
                system=system,
                warnings=warnings,
            )
            self._latest_snapshot = snapshot
            self._samples_collected += 1
            self._last_sample_at = timestamp
            self._history.append(
                MetricsHistoryPoint(
                    timestamp=timestamp,
                    cpu_percent=cpu.usage_percent if cpu.status == "available" else None,
                    memory_percent=memory.usage_percent if memory.status == "available" else None,
                    disk_percent=disk.usage_percent if disk.status == "available" else None,
                )
            )
            subscribers = list(self._subscribers)

        # Notify connected WebSocket subscribers without blocking slow clients
        for queue in subscribers:
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(snapshot)
            except asyncio.QueueFull:
                pass

        return snapshot

    async def get_latest_snapshot(self, *, force_refresh: bool = False) -> MetricsSnapshot:
        """Return the cached snapshot or trigger a fresh collection if requested/missing."""
        if force_refresh or self._latest_snapshot is None:
            return await self.collect_once()
        return self._latest_snapshot

    async def get_history(self, limit: int | None = None) -> list[MetricsHistoryPoint]:
        """Return historical usage points ordered oldest → newest."""
        async with self._lock:
            points = list(self._history)
        if limit is not None and limit > 0:
            return points[-limit:]
        return points

    def subscribe(self) -> asyncio.Queue[MetricsSnapshot]:
        """Subscribe a WebSocket consumer to receive live snapshots."""
        queue: asyncio.Queue[MetricsSnapshot] = asyncio.Queue(maxsize=4)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[MetricsSnapshot]) -> None:
        """Remove a WebSocket consumer queue cleanly."""
        self._subscribers.discard(queue)

    async def start(self) -> None:
        """Start the background periodic collection loop."""
        if self.is_running:
            return
        self._stop_event.clear()
        # Capture an initial reading right away so the first frontend request is instant.
        try:
            await self.collect_once()
        except Exception:  # pragma: no cover - defensive startup guard
            logger.exception("Initial telemetry sample failed; background loop will retry.")
        self._task = asyncio.create_task(self._run_loop(), name="telemetry-collector")
        logger.info(
            "Telemetry background collector started (interval=%.1fs).",
            self._refresh_interval,
        )

    async def stop(self) -> None:
        """Stop the background collector gracefully and clean up resources."""
        self._stop_event.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        self._subscribers.clear()
        logger.info("Telemetry background collector stopped.")

    async def _run_loop(self) -> None:
        """Continuously sample metrics at the configured refresh interval."""
        while not self._stop_event.is_set():
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._refresh_interval,
                )
            except TimeoutError:
                try:
                    await self.collect_once()
                except Exception:  # pragma: no cover - keep loop alive on unexpected failures
                    logger.exception("Error during scheduled telemetry collection.")
