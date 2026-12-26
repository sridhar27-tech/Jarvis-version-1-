"""
Conversation Tagging REST API Routes for JARVIS v2.2
"""

from fastapi import APIRouter
from pydantic import BaseModel
from core.conversation_tagger import conversation_tagger

router = APIRouter(prefix="/api/tags", tags=["Conversations"])


class TagTextRequest(BaseModel):
    text: str


@router.post("/classify")
async def classify_text(request: TagTextRequest):
    """Return suggested topic tags for a conversation snippet."""
    return {"tags": conversation_tagger.tag_text(request.text)}
