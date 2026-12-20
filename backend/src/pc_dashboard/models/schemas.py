"""Pydantic v2 data contracts returned and accepted by the dashboard API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

ReadingStatus = Literal["available", "unavailable"]
WarningSeverity = Literal["warning", "critical"]
ResourceName = Literal["cpu", "memory", "disk"]


class CpuMetrics(BaseModel):
    """CPU usage and hardware metadata."""

    status: ReadingStatus = "available"
    message: str | None = None
    usage_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    per_core_percent: list[float] = Field(default_factory=list)
    physical_cores: int | None = Field(default=None, ge=1)
    logical_cores: int | None = Field(default=None, ge=1)
    frequency_mhz: float | None = Field(default=None, ge=0.0)
    max_frequency_mhz: float | None = Field(default=None, ge=0.0)
    unit: str = "%"


class MemoryMetrics(BaseModel):
    """RAM and optional swap memory metrics."""

    status: ReadingStatus = "available"
    message: str | None = None
    total_bytes: int | None = Field(default=None, ge=0)
    used_bytes: int | None = Field(default=None, ge=0)
    available_bytes: int | None = Field(default=None, ge=0)
    total_gb: float | None = Field(default=None, ge=0.0)
    used_gb: float | None = Field(default=None, ge=0.0)
    available_gb: float | None = Field(default=None, ge=0.0)
    usage_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    swap_total_gb: float | None = Field(default=None, ge=0.0)
    swap_used_gb: float | None = Field(default=None, ge=0.0)
    swap_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    unit: str = "GB"


class DiskPartitionMetrics(BaseModel):
    """Disk usage statistics for a single drive/mount point."""

    device: str
    mountpoint: str
    filesystem: str | None = None
    status: ReadingStatus = "available"
    message: str | None = None
    total_bytes: int | None = Field(default=None, ge=0)
    used_bytes: int | None = Field(default=None, ge=0)
    free_bytes: int | None = Field(default=None, ge=0)
    total_gb: float | None = Field(default=None, ge=0.0)
    used_gb: float | None = Field(default=None, ge=0.0)
    free_gb: float | None = Field(default=None, ge=0.0)
    usage_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    unit: str = "GB"


class DiskMetrics(BaseModel):
    """Primary disk summary plus all detected accessible partitions."""

    status: ReadingStatus = "available"
    message: str | None = None
    primary_mount: str
    total_bytes: int | None = Field(default=None, ge=0)
    used_bytes: int | None = Field(default=None, ge=0)
    free_bytes: int | None = Field(default=None, ge=0)
    total_gb: float | None = Field(default=None, ge=0.0)
    used_gb: float | None = Field(default=None, ge=0.0)
    free_gb: float | None = Field(default=None, ge=0.0)
    usage_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    partitions: list[DiskPartitionMetrics] = Field(default_factory=list)
    unit: str = "GB"


class BatteryMetrics(BaseModel):
    """Optional battery status (unavailable on desktops without batteries)."""

    status: ReadingStatus = "unavailable"
    message: str | None = None
    percent: float | None = Field(default=None, ge=0.0, le=100.0)
    power_plugged: bool | None = None
    seconds_left: int | None = Field(default=None, ge=0)


class SystemInfo(BaseModel):
    """Basic local machine information."""

    status: ReadingStatus = "available"
    message: str | None = None
    hostname: str | None = None
    os_name: str | None = None
    os_version: str | None = None
    architecture: str | None = None
    processor: str | None = None
    python_version: str | None = None
    boot_time: datetime | None = None
    uptime_seconds: float | None = Field(default=None, ge=0.0)
    uptime_human: str = "Unavailable"
    battery: BatteryMetrics = Field(default_factory=BatteryMetrics)


class PerformanceWarning(BaseModel):
    """Alert generated when a resource reading exceeds a configured threshold."""

    resource: ResourceName
    severity: WarningSeverity
    current_percent: float = Field(ge=0.0, le=100.0)
    threshold_percent: float = Field(ge=0.0, le=100.0)
    message: str
    triggered_at: datetime


class MetricsSnapshot(BaseModel):
    """Unified snapshot of all PC performance readings at a single point in time."""

    timestamp: datetime
    refresh_interval_seconds: float = Field(ge=0.5, le=60.0)
    cpu: CpuMetrics
    memory: MemoryMetrics
    disk: DiskMetrics
    system: SystemInfo
    warnings: list[PerformanceWarning] = Field(default_factory=list)


class MetricsHistoryPoint(BaseModel):
    """Compact historical point for charts and trend lines."""

    timestamp: datetime
    cpu_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    memory_percent: float | None = Field(default=None, ge=0.0, le=100.0)
    disk_percent: float | None = Field(default=None, ge=0.0, le=100.0)


class ThresholdSettings(BaseModel):
    """Current warning and critical thresholds for monitored resources."""

    cpu_warning_percent: float = Field(ge=1.0, le=100.0)
    cpu_critical_percent: float = Field(ge=1.0, le=100.0)
    memory_warning_percent: float = Field(ge=1.0, le=100.0)
    memory_critical_percent: float = Field(ge=1.0, le=100.0)
    disk_warning_percent: float = Field(ge=1.0, le=100.0)
    disk_critical_percent: float = Field(ge=1.0, le=100.0)

    @model_validator(mode="after")
    def validate_pairs(self) -> ThresholdSettings:
        """Ensure each warning threshold is <= its critical threshold."""
        if self.cpu_warning_percent > self.cpu_critical_percent:
            raise ValueError("cpu_warning_percent cannot exceed cpu_critical_percent.")
        if self.memory_warning_percent > self.memory_critical_percent:
            raise ValueError("memory_warning_percent cannot exceed memory_critical_percent.")
        if self.disk_warning_percent > self.disk_critical_percent:
            raise ValueError("disk_warning_percent cannot exceed disk_critical_percent.")
        return self


class ThresholdUpdateRequest(BaseModel):
    """Partial update payload for runtime alert thresholds and refresh interval."""

    cpu_warning_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    cpu_critical_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    memory_warning_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    memory_critical_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    disk_warning_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    disk_critical_percent: float | None = Field(default=None, ge=1.0, le=100.0)
    refresh_interval_seconds: float | None = Field(default=None, ge=0.5, le=60.0)


class RuntimeSettingsResponse(BaseModel):
    """Combined runtime configuration exposed to the frontend."""

    refresh_interval_seconds: float
    thresholds: ThresholdSettings
    history_max_items: int


class HealthResponse(BaseModel):
    """Backend health and lifecycle status."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    timestamp: datetime
    collector_running: bool
    samples_collected: int = Field(ge=0)
    last_sample_at: datetime | None = None
    active_ws_clients: int = Field(ge=0)
    local_only_telemetry: bool = True


class AdvisoryItem(BaseModel):
    """Public reference note or optimization tip fetched via the web scraper."""

    topic: ResourceName
    title: str
    summary: str
    source_name: str
    source_url: str


class AdvisoriesResponse(BaseModel):
    """Response from the async web scraper endpoint."""

    source: Literal["live_scrape", "cache", "fallback"]
    fetched_at: datetime
    cache_expires_at: datetime | None = None
    note: str | None = None
    privacy_notice: str = (
        "Read-only public reference fetch. No local PC performance metrics are sent externally."
    )
    items: list[AdvisoryItem] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    """Consistent JSON error shape for API clients."""

    error: str
    detail: str
    timestamp: datetime
