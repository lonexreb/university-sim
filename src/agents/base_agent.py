"""
Abstract base agent combining:
- Generative Agents memory (stream, reflection, retrieval)
- Concordia component modularity
- Role-playing patterns for consistent persona behavior
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from .memory import Memory, MemorySystem

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


@dataclass
class AgentIdentity:
    """Core identity defining agent behavior and persona."""

    name: str
    role: str  # professor, student, staff, it_staff, management, applicant
    persona: str  # Natural language description (1-2 paragraphs)
    goals: List[str]
    traits: List[str]
    department: Optional[str] = None
    seniority: int = 0  # Years in role


class BaseAgent(ABC):
    """Abstract base class for all university agents.

    Each agent maintains its own identity, memory system, relationship
    graph, and planning state. Subclasses implement observe/plan/act
    for role-specific behavior.
    """

    COORDINATION_ACTIONS = {
        "send_message": "Send a direct message to another agent (params: recipient_id, content)",
        "broadcast": "Broadcast a message to a group (params: content, target_role [optional], target_department [optional])",
        "post_task": "Post a task to the shared task board (params: title, description, priority [low/medium/high/urgent], required_role [optional], department [optional])",
        "claim_task": "Claim an open task from the task board (params: task_id)",
        "complete_task": "Mark a claimed task as complete (params: task_id, result)",
    }

    def _allowed_coordination_actions(self) -> set:
        """Return the set of coordination actions this agent type can use.

        Override in subclasses to restrict.
        """
        return set(self.COORDINATION_ACTIONS.keys())

    def _get_all_actions(self) -> List[str]:
        """Return role-specific actions plus applicable coordination actions."""
        allowed = self._allowed_coordination_actions()
        return self.AVAILABLE_ACTIONS + [a for a in self.COORDINATION_ACTIONS if a in allowed]

    def _format_actions_for_prompt(self, actions: List[str]) -> str:
        """Format action list for LLM prompt, adding descriptions for coordination actions."""
        lines = []
        for a in actions:
            if a in self.COORDINATION_ACTIONS:
                lines.append(f"- {a}: {self.COORDINATION_ACTIONS[a]}")
            else:
                lines.append(f"- {a}")
        return "\n".join(lines)

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        initial_memories: Optional[List[str]] = None,
    ):
        self.id = str(uuid.uuid4())
        self.identity = identity
        self.llm = llm_gateway
        self.memory = MemorySystem(llm_gateway)
        self.current_plan: List[str] = []
        self.relationships: Dict[str, float] = {}  # agent_id -> strength

        # Seed memories synchronously (no LLM calls)
        if initial_memories:
            for mem in initial_memories:
                self.memory.add_sync(mem, "observation")

    @abstractmethod
    async def observe(self, environment_state: Dict) -> str:
        """Process environment and return observation summary."""

    @abstractmethod
    async def plan(self, observation: str) -> List[str]:
        """Generate action plan based on observation and memories."""

    @abstractmethod
    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Select and parameterize an action from the plan."""

    async def _build_context(self, situation: str) -> str:
        """Build prompt context from identity and relevant memories."""
        relevant_memories = await self.memory.retrieve(situation, k=15)

        memories_text = "\n".join(
            f"- {m.content}" for m in relevant_memories
        )
        goals_text = "\n".join(
            f"- {g}" for g in self.identity.goals
        )

        return (
            f"You are {self.identity.name}, a {self.identity.role}.\n\n"
            f"PERSONA:\n{self.identity.persona}\n\n"
            f"GOALS:\n{goals_text}\n\n"
            f"RELEVANT MEMORIES:\n{memories_text}\n\n"
            f"CURRENT SITUATION:\n{situation}"
        )

    def restore_state(self, saved_state: Dict[str, Any]):
        """Restore agent state from a persistence layer (Supabase or disk).

        Args:
            saved_state: dict with keys: memories, relationships, role_state, current_plan
        """
        # Restore memory stream
        memories = saved_state.get("memories", [])
        for mem_data in memories:
            memory = Memory(
                id=mem_data.get("memory_id", mem_data.get("id", "")),
                content=mem_data.get("content", ""),
                importance=float(mem_data.get("importance", 5.0)),
                memory_type=mem_data.get("memory_type", "observation"),
                embedding=mem_data.get("embedding"),
            )
            # Parse timestamp
            ts = mem_data.get("created_at") or mem_data.get("timestamp")
            if isinstance(ts, str):
                try:
                    memory.timestamp = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    pass
            self.memory.stream.append(memory)

        # Restore relationships
        if saved_state.get("relationships"):
            self.relationships = saved_state["relationships"]

        # Restore plan
        if saved_state.get("current_plan"):
            self.current_plan = saved_state["current_plan"]

        # Restore role-specific state
        role_state = saved_state.get("role_state", {})
        for key, value in role_state.items():
            if key != "current_plan" and hasattr(self, key):
                setattr(self, key, value)

    def update_relationship(self, other_id: str, delta: float):
        """Adjust relationship strength with another agent."""
        current = self.relationships.get(other_id, 0.0)
        self.relationships[other_id] = max(-1.0, min(1.0, current + delta))

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} "
            f"name={self.identity.name!r} "
            f"role={self.identity.role!r}>"
        )
