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
from typing import TYPE_CHECKING, Dict, List, Optional

from .memory import MemorySystem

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
