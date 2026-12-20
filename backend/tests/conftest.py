"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pc_dashboard.config import Settings  # noqa: E402


@pytest.fixture()
def test_settings() -> Settings:
    """Provide deterministic test configuration with scraping disabled by default."""
    return Settings(
        environment="testing",
        log_level="WARNING",
        refresh_interval_seconds=1.0,
        history_max_items=20,
        scraper_enabled=False,
    )
