"""Tests for the async web scraper service (HTML parsing, cache, and fallback)."""

from __future__ import annotations

import httpx

from pc_dashboard.config import Settings
from pc_dashboard.services.scraper import (
    AdvisoryScraperService,
    ScrapeTarget,
    extract_clean_summary,
)


def test_extract_clean_summary_strips_citations_and_truncates() -> None:
    html = """
    <html><body>
      <div class="mw-parser-output">
        <p>Short.</p>
        <p>A central processing unit [1] executes instructions [citation needed] from memory
        and coordinates arithmetic, logic, control, and input/output operations in a computer.</p>
      </div>
    </body></html>
    """
    summary = extract_clean_summary(html, max_chars=200)
    assert summary is not None
    assert "[1]" not in summary
    assert "[citation needed]" not in summary
    assert "central processing unit" in summary


async def test_scraper_live_then_cache() -> None:
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        body = (
            '<div class="mw-parser-output"><p>'
            "This is a sufficiently long test paragraph returned by the mock HTTP transport "
            "so BeautifulSoup extracts it cleanly for the PC Performance Dashboard backend."
            "</p></div>"
        )
        return httpx.Response(200, headers={"content-type": "text/html"}, text=body)

    settings = Settings(scraper_enabled=True, scraper_cache_ttl_seconds=300)
    targets = (
        ScrapeTarget(
            topic="cpu",
            title="Test CPU",
            source_name="MockSource",
            url="https://example.test/cpu",
        ),
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        service = AdvisoryScraperService(settings, targets=targets, http_client=client)
        first = await service.get_advisories()
        second = await service.get_advisories()

    assert first.source == "live_scrape"
    assert second.source == "cache"
    assert call_count == 1
    assert any(item.topic == "cpu" and item.source_name == "MockSource" for item in first.items)
    # Fallback fills the unconfigured topics (memory, disk)
    assert {item.topic for item in first.items} == {"cpu", "memory", "disk"}


async def test_scraper_falls_back_when_offline() -> None:
    def failing_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("No internet connection")

    settings = Settings(scraper_enabled=True)
    async with httpx.AsyncClient(transport=httpx.MockTransport(failing_handler)) as client:
        service = AdvisoryScraperService(settings, http_client=client)
        result = await service.get_advisories()

    assert result.source == "fallback"
    assert len(result.items) == 3
    assert result.note is not None
