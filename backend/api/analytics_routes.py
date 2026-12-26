"""
Analytics REST API Routes for JARVIS v2.2
"""

from fastapi import APIRouter
from core.analytics import usage_analytics

router = APIRouter(prefix="/api/analytics", tags=["System"])


@router.get("/summary")
async def get_analytics_summary():
    """Get aggregated skill, model, and feature usage counts."""
    return usage_analytics.summary()


@router.post("/reset")
async def reset_analytics():
    """Reset in-memory usage analytics counters."""
    usage_analytics.reset()
    return {"reset": True}
