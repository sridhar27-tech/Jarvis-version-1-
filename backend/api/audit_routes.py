"""
Audit Log REST API Routes for JARVIS v2.1
"""

from typing import Optional
from fastapi import APIRouter, Query
from core.audit import audit_logger

router = APIRouter(prefix="/api/audit", tags=["System"])


@router.get("/logs")
async def get_audit_logs(
    action: Optional[str] = Query(default=None),
    actor: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Query security and admin audit events with optional filters."""
    events = audit_logger.query(action=action, actor=actor, limit=limit, offset=offset)
    return {"count": len(events), "events": events}
