"""
RSS Feed & News Aggregation REST API Routes for JARVIS v2.0
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from integrations.rss_client import get_rss_client

router = APIRouter(prefix="/api/rss", tags=["Integrations"])


class AggregateFeedsRequest(BaseModel):
    urls: List[str] = Field(..., min_length=1, description="List of RSS/Atom feed URLs")
    count_per_feed: int = Field(default=5, ge=1, le=50)


@router.get("/status")
async def rss_status():
    """Check whether RSS feed parsing is available."""
    client = get_rss_client()
    return {"available": client.is_available()}


@router.get("/parse")
async def parse_feed(
    url: str = Query(..., description="RSS/Atom feed URL"),
    force_refresh: bool = Query(default=False, description="Bypass 15-minute feed cache"),
):
    """Parse a single RSS or Atom feed."""
    client = get_rss_client()
    return client.parse_feed(url, force_refresh=force_refresh)


@router.post("/aggregate")
async def aggregate_feeds(request: AggregateFeedsRequest):
    """Aggregate and sort articles across multiple RSS feeds."""
    client = get_rss_client()
    if not client.is_available():
        raise HTTPException(status_code=503, detail="RSS functionality not available. Install feedparser.")
    return client.aggregate_feeds(request.urls, count_per_feed=request.count_per_feed)
