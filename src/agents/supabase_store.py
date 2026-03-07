"""
Supabase-backed persistence for agent memory and state.

Replaces disk-based WorkspaceManager for cloud deployments.
Agents survive process restarts by loading their full state
(identity, memory stream, relationships, role-specific state)
from Supabase on boot.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from src.agents.base_agent import BaseAgent


class SupabaseMemoryStore:
    """Persist and restore agent state via Supabase.

    Tables used:
      - agent_memory: individual memory entries (stream)
      - agent_states: identity, relationships, role state snapshots

    Usage:
        store = SupabaseMemoryStore(supabase_client)
        store.save_agent(agent, run_id, step)
        state = store.load_agent_state(agent_id, run_id)
    """

    def __init__(self, supabase_client):
        self.sb = supabase_client

    # ── Save ───────────────────────────────────────────────────────

    def save_agent(self, agent: BaseAgent, run_id: str, step: int):
        """Persist full agent state to Supabase."""
        self._save_memories(agent, run_id)
        self._save_state_snapshot(agent, run_id, step)

    def save_all(self, agents: Dict[str, BaseAgent], run_id: str, step: int):
        """Checkpoint all agents to Supabase."""
        for agent in agents.values():
            self.save_agent(agent, run_id, step)

    def _save_memories(self, agent: BaseAgent, run_id: str):
        """Upsert all memories for an agent into agent_memory table."""
        if not agent.memory.stream:
            return

        rows = []
        for mem in agent.memory.stream:
            rows.append({
                "agent_id": agent.id,
                "simulation_run_id": run_id,
                "memory_id": mem.id,
                "content": mem.content,
                "importance": mem.importance,
                "memory_type": mem.memory_type,
                "embedding": mem.embedding,
                "created_at": mem.timestamp.isoformat(),
            })

        # Upsert in batches of 50
        for i in range(0, len(rows), 50):
            batch = rows[i:i + 50]
            self.sb.table("agent_memory").upsert(
                batch, on_conflict="agent_id,memory_id"
            ).execute()

    def _save_state_snapshot(self, agent: BaseAgent, run_id: str, step: int):
        """Save identity, relationships, and role state as a snapshot."""
        from src.agents.workspace import WorkspaceManager

        role_state = WorkspaceManager._extract_role_state(agent)

        # Serialize memory summary (recent 20 for the snapshot, full stream is in agent_memory)
        recent_memories = [
            {
                "id": m.id,
                "content": m.content,
                "importance": m.importance,
                "memory_type": m.memory_type,
            }
            for m in agent.memory.stream[-20:]
        ]

        self.sb.table("agent_states").upsert(
            {
                "simulation_run_id": run_id,
                "agent_id": agent.id,
                "agent_name": agent.identity.name,
                "step": step,
                "current_plan": role_state.get("current_plan", []),
                "relationships": agent.relationships,
                "recent_memories": recent_memories,
                "role_state": role_state,
                "identity": {
                    "name": agent.identity.name,
                    "role": agent.identity.role,
                    "persona": agent.identity.persona,
                    "goals": agent.identity.goals,
                    "traits": agent.identity.traits,
                    "department": agent.identity.department,
                    "seniority": agent.identity.seniority,
                },
            },
            on_conflict="simulation_run_id,agent_id",
        ).execute()

    # ── Load ───────────────────────────────────────────────────────

    def load_agent_state(
        self, agent_id: str, run_id: str
    ) -> Optional[Dict[str, Any]]:
        """Load full agent state from Supabase.

        Returns dict with keys: identity, memories, relationships, role_state, step
        or None if no saved state exists.
        """
        # Load state snapshot
        result = (
            self.sb.table("agent_states")
            .select("*")
            .eq("simulation_run_id", run_id)
            .eq("agent_id", agent_id)
            .order("step", desc=True)
            .limit(1)
            .execute()
        )
        if not result.data:
            return None

        snapshot = result.data[0]

        # Load full memory stream
        mem_result = (
            self.sb.table("agent_memory")
            .select("*")
            .eq("agent_id", agent_id)
            .eq("simulation_run_id", run_id)
            .order("created_at")
            .execute()
        )
        memories = mem_result.data if mem_result.data else []

        return {
            "identity": snapshot.get("identity"),
            "memories": memories,
            "relationships": snapshot.get("relationships", {}),
            "role_state": snapshot.get("role_state", {}),
            "current_plan": snapshot.get("current_plan", []),
            "step": snapshot.get("step", 0),
        }

    def load_all_agents(self, run_id: str) -> Dict[str, Dict[str, Any]]:
        """Load state for all agents in a simulation run."""
        result = (
            self.sb.table("agent_states")
            .select("agent_id")
            .eq("simulation_run_id", run_id)
            .execute()
        )
        if not result.data:
            return {}

        states = {}
        for row in result.data:
            agent_id = row["agent_id"]
            state = self.load_agent_state(agent_id, run_id)
            if state:
                states[agent_id] = state
        return states

    def get_latest_run_for_university(
        self, university_type: str
    ) -> Optional[str]:
        """Find the most recent completed/running run for a university type.

        Used for always-on mode: resume from last known state.
        """
        result = (
            self.sb.table("simulation_runs")
            .select("id")
            .eq("university_type", university_type)
            .in_("status", ["completed", "running", "paused"])
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            return result.data[0]["id"]
        return None
