"""WebSocket endpoint for live simulation event streaming."""

from __future__ import annotations

from typing import Optional, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.api.services.event_broadcaster import manager

router = APIRouter(tags=["websocket"])


@router.websocket("/api/ws/simulation/{sim_id}")
async def simulation_ws(websocket: WebSocket, sim_id: str, event_types: Optional[str] = None):
    """WebSocket for live simulation events.

    Query params:
        event_types: comma-separated list of event types to filter (optional)
    """
    allowed: Optional[Set[str]] = None
    if event_types:
        allowed = set(event_types.split(","))

    await manager.connect(sim_id, websocket, allowed)
    try:
        # Keep connection alive — client can send pings or control messages
        while True:
            data = await websocket.receive_text()
            # Could handle client commands here (e.g., filter updates)
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(sim_id, websocket)
