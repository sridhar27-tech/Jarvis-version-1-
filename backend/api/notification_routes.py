"""
Notifications REST API Routes for JARVIS v2.2
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from core.notifications import notification_hub

router = APIRouter(prefix="/api/notifications", tags=["System"])


class PushNotificationRequest(BaseModel):
    title: str
    body: str
    level: str = "info"


@router.get("")
async def list_notifications(unread_only: bool = Query(default=False)):
    """List JARVIS notifications."""
    return {"notifications": notification_hub.list_all(unread_only=unread_only)}


@router.post("")
async def push_notification(request: PushNotificationRequest):
    """Create a new notification."""
    return notification_hub.push(request.title, request.body, request.level)


@router.post("/{notification_id}/read")
async def mark_notification_read(notification_id: str):
    """Mark a notification as read."""
    if not notification_hub.mark_read(notification_id):
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"read": True, "id": notification_id}


@router.delete("")
async def clear_notifications():
    """Clear all notifications."""
    notification_hub.clear()
    return {"cleared": True}
