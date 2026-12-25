"""
Conversation Export & Import REST API Routes for JARVIS v2.1
"""

from datetime import datetime
from typing import List
from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from core.memory import memory

router = APIRouter(prefix="/api/export", tags=["Conversations"])


class ExportMessage(BaseModel):
    role: str
    content: str
    timestamp: str = ""


class ImportBackupRequest(BaseModel):
    messages: List[ExportMessage]


@router.get("/history")
async def export_history(format: str = Query(default="json", pattern="^(json|markdown)$")):
    """Export conversation history as JSON or Markdown."""
    messages = memory.get_history()
    if format == "markdown":
        lines = [f"# JARVIS Conversation Export ({datetime.utcnow().isoformat()})", ""]
        for msg in messages:
            role = "User" if msg.get("role") == "user" else "JARVIS"
            lines.append(f"### {role} ({msg.get('timestamp', '')})")
            lines.append(msg.get("content", ""))
            lines.append("")
        return PlainTextResponse("\n".join(lines), media_type="text/markdown")
    return {"exported_at": datetime.utcnow().isoformat(), "count": len(messages), "messages": messages}


@router.post("/import")
async def import_history(payload: ImportBackupRequest):
    """Import conversation messages into memory."""
    imported = 0
    for msg in payload.messages:
        memory.add_message(msg.role, msg.content)
        imported += 1
    return {"imported": imported}
