"""
Server-Sent Events (SSE) Chat Streaming Endpoint for JARVIS v2.1
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from api.schemas import ChatRequest
from core.brain import brain
from core.memory import memory
from core.skills import get_skill_for_query
from core.streaming import stream_text_as_sse

router = APIRouter(tags=["WebSocket"])


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream JARVIS chat responses over Server-Sent Events (SSE)."""
    memory.add_message("user", request.message)
    skill = get_skill_for_query(request.message)
    if skill:
        response_text = skill.execute(request.message)
    else:
        context = memory.get_conversation_context()
        response_text = brain.think(request.message, context)
    memory.add_message("assistant", response_text)

    return StreamingResponse(
        stream_text_as_sse(response_text, model_used=brain.model),
        media_type="text/event-stream",
    )
