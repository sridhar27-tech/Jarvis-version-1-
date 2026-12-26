"""
Clipboard History REST API Routes for JARVIS v2.2
"""

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from core.clipboard import clipboard_history

router = APIRouter(prefix="/api/clipboard", tags=["System"])


class SaveClipboardRequest(BaseModel):
    text: str = Field(..., min_length=1)
    source: str = "desktop"


@router.get("")
async def list_clipboard(limit: int = Query(default=25, ge=1, le=100)):
    """List recent clipboard snippets."""
    return {"entries": clipboard_history.list_entries(limit=limit)}


@router.post("")
async def save_clipboard(request: SaveClipboardRequest):
    """Save a text snippet into clipboard history."""
    return clipboard_history.add(request.text, request.source)


@router.delete("")
async def clear_clipboard():
    """Clear clipboard history."""
    clipboard_history.clear()
    return {"cleared": True}
