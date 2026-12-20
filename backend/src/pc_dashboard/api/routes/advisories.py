"""Web-scraped public performance reference endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Query

from pc_dashboard.api.dependencies import ScraperDep
from pc_dashboard.models.schemas import AdvisoriesResponse

router = APIRouter(prefix="/advisories", tags=["Advisories"])


@router.get(
    "",
    response_model=AdvisoriesResponse,
    summary="Get public reference notes scraped asynchronously from the web",
)
async def get_advisories(
    scraper: ScraperDep,
    refresh: bool = Query(
        default=False,
        description="Bypass the in-memory TTL cache and scrape public reference pages again.",
    ),
) -> AdvisoriesResponse:
    """Return read-only CPU, RAM, and disk reference summaries.

    No local PC metrics are ever transmitted during this request (NFR-05).
    """
    return await scraper.get_advisories(force_refresh=refresh)
