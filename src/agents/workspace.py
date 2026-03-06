"""
Per-agent workspace persistence inspired by OpenClaw's agent workspaces.

Each agent gets a directory under the workspace root:
  workspaces/<agent_id>/
    identity.json    - AgentIdentity snapshot
    memory.json      - Serialized memory stream
    state.json       - Role-specific state (publications, GPA, etc.)
    relationships.json - Relationship graph

Supports save/load for checkpoint-resume and post-hoc analysis.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from src.agents.base_agent import BaseAgent


class AgentWorkspace:
    """Manage persistent storage for a single agent."""

    def __init__(self, agent_id: str, root_dir: Path):
        self.agent_id = agent_id
        self.dir = root_dir / agent_id
        self.dir.mkdir(parents=True, exist_ok=True)

    def save_identity(self, identity) -> Path:
        """Save agent identity to disk."""
        path = self.dir / "identity.json"
        data = {
            "name": identity.name,
            "role": identity.role,
            "persona": identity.persona,
            "goals": identity.goals,
            "traits": identity.traits,
            "department": identity.department,
            "seniority": identity.seniority,
        }
        path.write_text(json.dumps(data, indent=2))
        return path

    def save_memory(self, memory_stream: list) -> Path:
        """Serialize memory stream to disk."""
        path = self.dir / "memory.json"
        memories = []
        for mem in memory_stream:
            memories.append({
                "id": mem.id,
                "timestamp": mem.timestamp.isoformat(),
                "content": mem.content,
                "importance": mem.importance,
                "memory_type": mem.memory_type,
            })
        path.write_text(json.dumps(memories, indent=2))
        return path

    def save_state(self, state: Dict[str, Any]) -> Path:
        """Save role-specific state (publications, GPA, courses, etc.)."""
        path = self.dir / "state.json"
        path.write_text(json.dumps(state, indent=2, default=str))
        return path

    def save_relationships(self, relationships: Dict[str, float]) -> Path:
        """Save relationship graph."""
        path = self.dir / "relationships.json"
        path.write_text(json.dumps(relationships, indent=2))
        return path

    def load_identity(self) -> Optional[Dict]:
        """Load identity from disk."""
        path = self.dir / "identity.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def load_memory(self) -> Optional[List[Dict]]:
        """Load serialized memory stream."""
        path = self.dir / "memory.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def load_state(self) -> Optional[Dict]:
        """Load role-specific state."""
        path = self.dir / "state.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def load_relationships(self) -> Optional[Dict[str, float]]:
        """Load relationship graph."""
        path = self.dir / "relationships.json"
        if path.exists():
            return json.loads(path.read_text())
        return None

    def exists(self) -> bool:
        """Check if workspace has saved data."""
        return (self.dir / "identity.json").exists()


class WorkspaceManager:
    """Manage workspaces for all agents in a simulation run.

    Usage:
        manager = WorkspaceManager(Path("results/workspaces/run_001"))
        manager.save_all(agents)            # Checkpoint
        manager.save_agent(agent)           # Save single agent
        states = manager.load_all()         # Restore
    """

    def __init__(self, root_dir: Path):
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self._workspaces: Dict[str, AgentWorkspace] = {}

    def get_workspace(self, agent_id: str) -> AgentWorkspace:
        """Get or create workspace for an agent."""
        if agent_id not in self._workspaces:
            self._workspaces[agent_id] = AgentWorkspace(agent_id, self.root_dir)
        return self._workspaces[agent_id]

    def save_agent(self, agent: BaseAgent):
        """Save a single agent's full state to its workspace."""
        ws = self.get_workspace(agent.id)
        ws.save_identity(agent.identity)
        ws.save_memory(agent.memory.stream)
        ws.save_relationships(agent.relationships)

        # Save role-specific state
        state = self._extract_role_state(agent)
        ws.save_state(state)

    def save_all(self, agents: Dict[str, BaseAgent]):
        """Checkpoint all agents."""
        for agent_id, agent in agents.items():
            self.save_agent(agent)

    def load_all(self) -> Dict[str, Dict[str, Any]]:
        """Load all agent workspaces. Returns {agent_id: {identity, memory, state, relationships}}."""
        results = {}
        if not self.root_dir.exists():
            return results

        for agent_dir in self.root_dir.iterdir():
            if not agent_dir.is_dir():
                continue
            agent_id = agent_dir.name
            ws = self.get_workspace(agent_id)
            if ws.exists():
                results[agent_id] = {
                    "identity": ws.load_identity(),
                    "memory": ws.load_memory(),
                    "state": ws.load_state(),
                    "relationships": ws.load_relationships(),
                }
        return results

    def list_agents(self) -> List[str]:
        """List all agent IDs with saved workspaces."""
        if not self.root_dir.exists():
            return []
        return [
            d.name for d in self.root_dir.iterdir()
            if d.is_dir() and (d / "identity.json").exists()
        ]

    @staticmethod
    def _extract_role_state(agent: BaseAgent) -> Dict[str, Any]:
        """Extract role-specific state from an agent for serialization."""
        state: Dict[str, Any] = {
            "current_plan": agent.current_plan,
        }

        # Professor
        if hasattr(agent, "publications"):
            state["publications"] = agent.publications
        if hasattr(agent, "grants"):
            state["grants"] = agent.grants
        if hasattr(agent, "advisees"):
            state["advisees"] = agent.advisees
        if hasattr(agent, "courses"):
            state["courses"] = agent.courses
        if hasattr(agent, "research_focus"):
            state["research_focus"] = agent.research_focus

        # Student
        if hasattr(agent, "level"):
            state["level"] = agent.level
        if hasattr(agent, "gpa"):
            state["gpa"] = agent.gpa
        if hasattr(agent, "courses_enrolled"):
            state["courses_enrolled"] = agent.courses_enrolled
        if hasattr(agent, "advisor_id"):
            state["advisor_id"] = agent.advisor_id
        if hasattr(agent, "skills"):
            state["skills"] = agent.skills

        # Staff
        if hasattr(agent, "staff_type"):
            state["staff_type"] = agent.staff_type

        # IT
        if hasattr(agent, "specialization"):
            state["specialization"] = agent.specialization

        # Management
        if hasattr(agent, "management_role"):
            state["management_role"] = agent.management_role
        if hasattr(agent, "budget_authority"):
            state["budget_authority"] = agent.budget_authority

        return state
