"""
Event system for real-time simulation broadcasting.

Provides a pub/sub EventBus that the SimulationEngine emits to,
and consumers (WebSocket broadcaster, Supabase persister) subscribe to.
When no subscribers are attached (CLI mode), events are silently dropped.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Coroutine, Dict, List, Optional


class SimEventType(Enum):
    SIMULATION_START = "simulation_start"
    SIMULATION_END = "simulation_end"
    STEP_START = "step_start"
    PHASE_CHANGE = "phase_change"
    AGENT_OBSERVE = "agent_observe"
    AGENT_PLAN = "agent_plan"
    AGENT_ACT = "agent_act"
    GM_RESOLVE = "gm_resolve"
    METRICS_UPDATE = "metrics_update"
    AGENT_INJECT = "agent_inject"
    MEMORY_REFLECT = "memory_reflect"
    CHECKPOINT = "checkpoint"
    ERROR = "error"
    ADMISSION_REQUEST = "admission_request"
    ADMISSION_DECISION = "admission_decision"


@dataclass
class SimEvent:
    event_type: SimEventType
    step: int
    data: Dict[str, Any] = field(default_factory=dict)
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    sequence_num: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "step": self.step,
            "data": self.data,
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "timestamp": self.timestamp,
            "sequence_num": self.sequence_num,
        }


# Type alias for event handler coroutines
EventHandler = Callable[[SimEvent], Coroutine[Any, Any, None]]


class EventBus:
    """Async pub/sub event bus for simulation events.

    Subscribers register handlers for specific event types or all events.
    Emit calls all matching handlers concurrently via asyncio.gather.
    """

    def __init__(self):
        self._handlers: Dict[SimEventType, List[EventHandler]] = {}
        self._global_handlers: List[EventHandler] = []
        self._sequence: int = 0

    def subscribe(self, event_type: SimEventType, handler: EventHandler):
        """Subscribe to a specific event type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler):
        """Subscribe to all event types."""
        self._global_handlers.append(handler)

    def unsubscribe(self, event_type: SimEventType, handler: EventHandler):
        """Remove a handler for a specific event type."""
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h is not handler
            ]

    def unsubscribe_all(self, handler: EventHandler):
        """Remove a global handler."""
        self._global_handlers = [
            h for h in self._global_handlers if h is not handler
        ]

    async def emit(self, event: SimEvent):
        """Emit an event to all matching handlers."""
        self._sequence += 1
        event.sequence_num = self._sequence

        handlers: List[EventHandler] = list(self._global_handlers)
        if event.event_type in self._handlers:
            handlers.extend(self._handlers[event.event_type])

        if not handlers:
            return

        await asyncio.gather(
            *(h(event) for h in handlers),
            return_exceptions=True,
        )
