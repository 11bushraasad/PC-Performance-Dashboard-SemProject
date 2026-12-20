"""Typed application settings loaded from environment variables or a `.env` file."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the PC Performance Dashboard backend."""

    model_config = SettingsConfigDict(
        env_prefix="PCD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PC Performance Dashboard API"
    app_version: str = "0.2.0"
    environment: Literal["development", "testing", "production"] = "development"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Telemetry collection settings
    refresh_interval_seconds: float = Field(default=2.0, ge=0.5, le=60.0)
    history_max_items: int = Field(default=120, ge=10, le=3600)
    disk_mount_path: str | None = None

    # Performance warning thresholds (%)
    cpu_warning_percent: float = Field(default=80.0, ge=1.0, le=100.0)
    cpu_critical_percent: float = Field(default=95.0, ge=1.0, le=100.0)
    memory_warning_percent: float = Field(default=80.0, ge=1.0, le=100.0)
    memory_critical_percent: float = Field(default=92.0, ge=1.0, le=100.0)
    disk_warning_percent: float = Field(default=85.0, ge=1.0, le=100.0)
    disk_critical_percent: float = Field(default=95.0, ge=1.0, le=100.0)

    # CORS configuration so a separate frontend can connect easily
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "null",
        ]
    )

    # Read-only web scraping settings (no local PC metrics are ever sent externally)
    scraper_enabled: bool = True
    scraper_timeout_seconds: float = Field(default=8.0, ge=1.0, le=30.0)
    scraper_cache_ttl_seconds: int = Field(default=900, ge=30, le=86400)
    scraper_user_agent: str = "PCPerformanceDashboard/0.2.0 (Educational SCD Project)"

    @model_validator(mode="after")
    def validate_threshold_ordering(self) -> Settings:
        """Ensure warning thresholds never exceed critical thresholds."""
        pairs = (
            ("cpu", self.cpu_warning_percent, self.cpu_critical_percent),
            ("memory", self.memory_warning_percent, self.memory_critical_percent),
            ("disk", self.disk_warning_percent, self.disk_critical_percent),
        )
        for resource, warning, critical in pairs:
            if warning > critical:
                raise ValueError(
                    f"{resource}_warning_percent ({warning}) cannot be greater than "
                    f"{resource}_critical_percent ({critical})."
                )
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
