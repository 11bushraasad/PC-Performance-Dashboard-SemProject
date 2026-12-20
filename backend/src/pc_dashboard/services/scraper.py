"""Async web scraper service for read-only public performance reference notes.

Privacy guarantee (NFR-05):
    This service only sends outbound HTTP GET requests to public reference URLs.
    No local CPU, memory, disk, hostname, or OS metrics are ever transmitted.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx
from bs4 import BeautifulSoup

from pc_dashboard.config import Settings
from pc_dashboard.models.schemas import AdvisoriesResponse, AdvisoryItem, ResourceName
from pc_dashboard.utils.formatting import utc_now

logger = logging.getLogger(__name__)

_CITATION_PATTERN = re.compile(r"\[[^\]]*\]")
_WHITESPACE_PATTERN = re.compile(r"\s+")
_SPACE_BEFORE_PUNCT_PATTERN = re.compile(r"\s+([,.;:!?)\]])")
_SPACE_AFTER_OPEN_PATTERN = re.compile(r"([(\[])\s+")


@dataclass(frozen=True)
class ScrapeTarget:
    """Definition of a public reference page to scrape."""

    topic: ResourceName
    title: str
    source_name: str
    url: str


DEFAULT_TARGETS: tuple[ScrapeTarget, ...] = (
    ScrapeTarget(
        topic="cpu",
        title="CPU Utilization Overview",
        source_name="Wikipedia",
        url="https://en.wikipedia.org/wiki/Central_processing_unit",
    ),
    ScrapeTarget(
        topic="memory",
        title="RAM & Memory Overview",
        source_name="Wikipedia",
        url="https://en.wikipedia.org/wiki/Random-access_memory",
    ),
    ScrapeTarget(
        topic="disk",
        title="Disk Storage Overview",
        source_name="Wikipedia",
        url="https://en.wikipedia.org/wiki/Disk_storage",
    ),
)

FALLBACK_ADVISORIES: tuple[AdvisoryItem, ...] = (
    AdvisoryItem(
        topic="cpu",
        title="Keep CPU Usage Balanced",
        summary=(
            "Sustained CPU usage above 80% can slow down multitasking. Close idle background "
            "apps or check heavy browser tabs and build processes when utilization spikes."
        ),
        source_name="Built-in Reference",
        source_url="https://en.wikipedia.org/wiki/Central_processing_unit",
    ),
    AdvisoryItem(
        topic="memory",
        title="Manage Available RAM",
        summary=(
            "When RAM usage stays near capacity, the OS relies on slower disk swapping. "
            "Closing unused editors, tabs, or startup programs frees memory quickly."
        ),
        source_name="Built-in Reference",
        source_url="https://en.wikipedia.org/wiki/Random-access_memory",
    ),
    AdvisoryItem(
        topic="disk",
        title="Maintain Free Disk Headroom",
        summary=(
            "Keeping at least 10-15% of your primary drive free helps prevent slowdowns, "
            "supports OS updates, and gives temporary caches space to operate reliably."
        ),
        source_name="Built-in Reference",
        source_url="https://en.wikipedia.org/wiki/Disk_storage",
    ),
)


def extract_clean_summary(html: str, max_chars: int = 320) -> str | None:
    """Parse HTML with BeautifulSoup and return the first clean, informative paragraph."""
    if not html or not html.strip():
        return None

    soup = BeautifulSoup(html, "html.parser")
    # Scope to the main content region first; Wikipedia pages can contain multiple
    # `div.mw-parser-output` blocks (e.g., short banners before the actual article body).
    candidates = [
        soup.select_one("#mw-content-text"),
        soup.find("article"),
        soup.find("main"),
        soup,
    ]

    for container in candidates:
        if container is None:
            continue
        for paragraph in container.find_all("p"):
            text = paragraph.get_text(separator=" ", strip=True)
            text = _CITATION_PATTERN.sub("", text)
            text = _WHITESPACE_PATTERN.sub(" ", text)
            text = _SPACE_BEFORE_PUNCT_PATTERN.sub(r"\1", text)
            text = _SPACE_AFTER_OPEN_PATTERN.sub(r"\1", text).strip()
            if len(text) >= 80:
                if len(text) <= max_chars:
                    return text
                truncated = text[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:")
                return f"{truncated}..."

    return None


class AdvisoryScraperService:
    """Fetches, parses, caches, and gracefully falls back for public reference notes."""

    def __init__(
        self,
        settings: Settings,
        *,
        targets: tuple[ScrapeTarget, ...] = DEFAULT_TARGETS,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._targets = targets
        self._owns_client = http_client is None
        self._client = http_client
        self._cache_items: list[AdvisoryItem] | None = None
        self._cache_fetched_at: datetime | None = None
        self._cache_expires_at: datetime | None = None
        self._lock = asyncio.Lock()

    async def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self._settings.scraper_timeout_seconds),
                follow_redirects=True,
                headers={
                    "User-Agent": self._settings.scraper_user_agent,
                    "Accept": "text/html,application/xhtml+xml",
                },
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying async HTTP client if owned by this service."""
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _scrape_target(
        self, client: httpx.AsyncClient, target: ScrapeTarget
    ) -> AdvisoryItem | None:
        """Fetch and parse a single public HTML page defensively."""
        try:
            response = await client.get(target.url)
            response.raise_for_status()
        except (httpx.HTTPError, OSError) as exc:
            logger.warning("Scraper request failed for %s: %s", target.url, exc)
            return None

        content_type = response.headers.get("content-type", "").lower()
        if "html" not in content_type:
            logger.warning("Unexpected content-type '%s' from %s", content_type, target.url)
            return None

        summary = extract_clean_summary(response.text)
        if not summary:
            logger.warning("Could not extract summary paragraph from %s", target.url)
            return None

        return AdvisoryItem(
            topic=target.topic,
            title=target.title,
            summary=summary,
            source_name=target.source_name,
            source_url=target.url,
        )

    async def get_advisories(self, *, force_refresh: bool = False) -> AdvisoriesResponse:
        """Return cached or freshly scraped public reference advisories."""
        now = utc_now()

        if not self._settings.scraper_enabled:
            return AdvisoriesResponse(
                source="fallback",
                fetched_at=now,
                note=(
                    "Web scraping is disabled by configuration; "
                    "returning built-in reference notes."
                ),
                items=list(FALLBACK_ADVISORIES),
            )

        async with self._lock:
            cache_valid = (
                not force_refresh
                and self._cache_items is not None
                and self._cache_expires_at is not None
                and now < self._cache_expires_at
            )
            if cache_valid and self._cache_fetched_at is not None:
                return AdvisoriesResponse(
                    source="cache",
                    fetched_at=self._cache_fetched_at,
                    cache_expires_at=self._cache_expires_at,
                    items=list(self._cache_items),
                )

            client = await self._ensure_client()
            results = await asyncio.gather(
                *(self._scrape_target(client, target) for target in self._targets),
                return_exceptions=False,
            )
            scraped_items = [item for item in results if item is not None]

            if scraped_items:
                # Fill any individually failed topic with the built-in fallback
                scraped_topics = {item.topic for item in scraped_items}
                merged = list(scraped_items)
                for fallback in FALLBACK_ADVISORIES:
                    if fallback.topic not in scraped_topics:
                        merged.append(fallback)

                expires_at = now + timedelta(seconds=self._settings.scraper_cache_ttl_seconds)
                self._cache_items = merged
                self._cache_fetched_at = now
                self._cache_expires_at = expires_at
                note = None
                if len(scraped_items) < len(self._targets):
                    note = (
                        f"Scraped {len(scraped_items)}/{len(self._targets)} sources; "
                        "built-in fallback used for unavailable topics."
                    )
                return AdvisoriesResponse(
                    source="live_scrape",
                    fetched_at=now,
                    cache_expires_at=expires_at,
                    note=note,
                    items=list(merged),
                )

            return AdvisoriesResponse(
                source="fallback",
                fetched_at=now,
                note=(
                    "Unable to reach external reference pages right now; "
                    "returning built-in offline reference notes."
                ),
                items=list(FALLBACK_ADVISORIES),
            )
