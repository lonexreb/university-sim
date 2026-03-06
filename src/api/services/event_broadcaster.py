"""WebSocket connection manager for broadcasting simulation events."""

from __future__ import annotations

import asyncio
import json
from typing import Dict, List, Optional, Set

from fastapi import WebSocket

from src.core.events import SimEvent


class ConnectionManager:
    """Manages WebSocket connections grouped by simulation run ID.

    Supports optional event_type filtering per connection.
    """

    def __init__(self):
        # sim_id -> list of (websocket, allowed_event_types | None)
        self._connections: Dict[str, List[tuple[WebSocket, Optional[Set[str]]]]] = {}

    async def connect(
        self,
        sim_id: str,
        websocket: WebSocket,
        event_types: Optional[Set[str]] = None,
    ):
        await websocket.accept()
        if sim_id not in self._connections:
            self._connections[sim_id] = []
        self._connections[sim_id].append((websocket, event_types))

    def disconnect(self, sim_id: str, websocket: WebSocket):
        if sim_id in self._connections:
            self._connections[sim_id] = [
                (ws, et) for ws, et in self._connections[sim_id] if ws is not websocket
            ]
            if not self._connections[sim_id]:
                del self._connections[sim_id]

    async def broadcast(self, sim_id: str, event: SimEvent):
        """Send event to all connected clients for this simulation."""
        connections = self._connections.get(sim_id, [])
        if not connections:
            return

        payload = json.dumps(event.to_dict(), default=str)
        dead: list[WebSocket] = []

        for ws, allowed_types in connections:
            if allowed_types and event.event_type.value not in allowed_types:
                continue
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)

        for ws in dead:
            self.disconnect(sim_id, ws)

    def has_connections(self, sim_id: str) -> bool:
        return bool(self._connections.get(sim_id))


# Singleton
manager = ConnectionManager()
