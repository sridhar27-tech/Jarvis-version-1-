"""
WebSocket Real-Time Chat & Events Routes for JARVIS v2.0
"""

from datetime import datetime
import json
import logging
from typing import Dict, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    """Manages active WebSocket connections by client ID."""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections[client_id] = websocket
        logger.info(f"WebSocket client connected: {client_id} (total={len(self.active_connections)})")

    def disconnect(self, client_id: str) -> None:
        self.active_connections.pop(client_id, None)
        logger.info(f"WebSocket client disconnected: {client_id} (total={len(self.active_connections)})")

    async def send_personal_message(self, client_id: str, message: dict) -> bool:
        websocket = self.active_connections.get(client_id)
        if websocket is None:
            return False
        await websocket.send_json(message)
        return True

    async def broadcast(self, message: dict) -> int:
        sent = 0
        disconnected: List[str] = []
        for client_id, websocket in list(self.active_connections.items()):
            try:
                await websocket.send_json(message)
                sent += 1
            except Exception:
                disconnected.append(client_id)
        for client_id in disconnected:
            self.disconnect(client_id)
        return sent

    @property
    def connection_count(self) -> int:
        return len(self.active_connections)


ws_manager = ConnectionManager()


@router.get("/api/ws/status")
async def websocket_status():
    """Return active WebSocket connection count and connected client IDs."""
    return {
        "active_connections": ws_manager.connection_count,
        "clients": list(ws_manager.active_connections.keys()),
    }


@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """Bidirectional WebSocket endpoint for real-time chat, ping, and broadcast events."""
    await ws_manager.connect(client_id, websocket)
    await ws_manager.send_personal_message(
        client_id,
        {
            "type": "connected",
            "client_id": client_id,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                payload = json.loads(raw_data)
            except json.JSONDecodeError:
                payload = {"type": "chat", "message": raw_data}

            msg_type = payload.get("type", "chat")

            if msg_type == "ping":
                await ws_manager.send_personal_message(
                    client_id,
                    {"type": "pong", "timestamp": datetime.utcnow().isoformat()},
                )
                continue

            if msg_type == "chat":
                user_text = str(payload.get("message", "")).strip()
                if not user_text:
                    await ws_manager.send_personal_message(
                        client_id,
                        {"type": "error", "detail": "Empty message"},
                    )
                    continue

                from core.brain import brain
                from core.memory import memory
                from core.skills import get_skill_for_query

                memory.add_message("user", user_text)
                skill = get_skill_for_query(user_text)
                if skill:
                    reply = skill.execute(user_text)
                else:
                    context = memory.get_conversation_context()
                    reply = brain.think(user_text, context)
                memory.add_message("assistant", reply)

                await ws_manager.send_personal_message(
                    client_id,
                    {
                        "type": "chat_response",
                        "response": reply,
                        "model_used": brain.model,
                        "timestamp": datetime.utcnow().isoformat(),
                    },
                )
            else:
                await ws_manager.send_personal_message(
                    client_id,
                    {"type": "ack", "received_type": msg_type, "timestamp": datetime.utcnow().isoformat()},
                )
    except WebSocketDisconnect:
        ws_manager.disconnect(client_id)
