"""
Webhooks REST API Routes for JARVIS v2.2
"""

from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from core.webhooks import webhook_dispatcher

router = APIRouter(prefix="/api/webhooks", tags=["Integrations"])


class RegisterWebhookRequest(BaseModel):
    url: str = Field(..., min_length=8)
    events: List[str] = Field(default_factory=lambda: ["*"])
    secret: str = ""


@router.get("")
async def list_webhooks():
    """List registered webhook subscriptions."""
    return {"webhooks": webhook_dispatcher.list_subscriptions()}


@router.post("")
async def register_webhook(request: RegisterWebhookRequest):
    """Register a new webhook endpoint."""
    sub = webhook_dispatcher.register(request.url, request.events, request.secret)
    return sub.to_dict()


@router.delete("/{webhook_id}")
async def delete_webhook(webhook_id: str):
    """Remove a registered webhook subscription."""
    if not webhook_dispatcher.remove(webhook_id):
        raise HTTPException(status_code=404, detail="Webhook not found")
    return {"deleted": True, "webhook_id": webhook_id}
