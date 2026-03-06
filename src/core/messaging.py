"""
Inter-agent messaging system inspired by OpenClaw's SendMessage.

Agents can communicate directly (P2P) or broadcast to groups,
enabling emergent coordination beyond the Game Master's top-down resolution.
Messages are async, queued per-agent, and optionally logged for metrics.
"""

from __future__ import annotations

import uuid
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
from collections import defaultdict


class MessageType(Enum):
    DIRECT = "direct"           # P2P message
    BROADCAST = "broadcast"     # To all agents or filtered group
    REQUEST = "request"         # Requesting action/info from another agent
    RESPONSE = "response"       # Response to a request


@dataclass
class AgentMessage:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    recipient_id: Optional[str] = None        # None for broadcasts
    message_type: MessageType = MessageType.DIRECT
    content: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    # For broadcasts: filter by role or department
    target_role: Optional[str] = None
    target_department: Optional[str] = None
    # Threading
    reply_to: Optional[str] = None            # ID of message being replied to
    timestamp: float = field(default_factory=time.time)
    read: bool = False


class MessageRouter:
    """Central message router managing agent inboxes and delivery.

    Inspired by OpenClaw's Gateway routing pattern — messages are
    routed by (agent_id, role, department) bindings.
    """

    def __init__(self):
        self._inboxes: Dict[str, List[AgentMessage]] = defaultdict(list)
        self._agent_roles: Dict[str, str] = {}          # agent_id -> role
        self._agent_departments: Dict[str, str] = {}    # agent_id -> department
        self._message_log: List[AgentMessage] = []
        self._handlers: List[Callable] = []              # on-message callbacks

    def register_agent(self, agent_id: str, role: str, department: Optional[str] = None):
        """Register an agent for message routing."""
        self._agent_roles[agent_id] = role
        if department:
            self._agent_departments[agent_id] = department

    def unregister_agent(self, agent_id: str):
        """Remove an agent from routing."""
        self._agent_roles.pop(agent_id, None)
        self._agent_departments.pop(agent_id, None)
        self._inboxes.pop(agent_id, None)

    def send(self, message: AgentMessage) -> List[str]:
        """Route a message to the appropriate inbox(es). Returns list of recipient IDs."""
        self._message_log.append(message)
        recipients: List[str] = []

        if message.message_type == MessageType.BROADCAST:
            # Deliver to all matching agents (excluding sender)
            for agent_id in self._agent_roles:
                if agent_id == message.sender_id:
                    continue
                if message.target_role and self._agent_roles.get(agent_id) != message.target_role:
                    continue
                if message.target_department and self._agent_departments.get(agent_id) != message.target_department:
                    continue
                self._inboxes[agent_id].append(message)
                recipients.append(agent_id)
        else:
            # Direct/request/response — deliver to specific recipient
            if message.recipient_id and message.recipient_id in self._agent_roles:
                self._inboxes[message.recipient_id].append(message)
                recipients.append(message.recipient_id)

        # Fire callbacks
        for handler in self._handlers:
            handler(message, recipients)

        return recipients

    def get_inbox(self, agent_id: str, unread_only: bool = False) -> List[AgentMessage]:
        """Get messages for an agent."""
        messages = self._inboxes.get(agent_id, [])
        if unread_only:
            return [m for m in messages if not m.read]
        return list(messages)

    def mark_read(self, agent_id: str, message_id: Optional[str] = None):
        """Mark message(s) as read."""
        for msg in self._inboxes.get(agent_id, []):
            if message_id is None or msg.id == message_id:
                msg.read = True

    def clear_inbox(self, agent_id: str):
        """Clear all messages from an agent's inbox."""
        self._inboxes[agent_id].clear()

    def on_message(self, handler: Callable):
        """Register a callback for when messages are sent."""
        self._handlers.append(handler)

    def get_stats(self) -> Dict[str, Any]:
        """Messaging statistics for metrics tracking."""
        total = len(self._message_log)
        by_type = defaultdict(int)
        by_sender = defaultdict(int)
        for msg in self._message_log:
            by_type[msg.message_type.value] += 1
            by_sender[msg.sender_id] += 1

        return {
            "total_messages": total,
            "by_type": dict(by_type),
            "unique_senders": len(by_sender),
            "busiest_sender": max(by_sender, key=by_sender.get) if by_sender else None,
            "avg_inbox_size": (
                sum(len(v) for v in self._inboxes.values()) / max(len(self._inboxes), 1)
            ),
        }

    def get_communication_graph_edges(self) -> List[tuple]:
        """Extract directed edges (sender, recipient) for network analysis."""
        edges = []
        for msg in self._message_log:
            if msg.message_type != MessageType.BROADCAST and msg.recipient_id:
                edges.append((msg.sender_id, msg.recipient_id))
        return edges
