"""Agent persistence logic (Moltbook CRUD)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from src.api.models.database import get_supabase
from src.api.models.schemas import AgentCreate, AgentUpdate


async def create_agent(data: AgentCreate) -> Dict[str, Any]:
    sb = get_supabase()
    row = {
        "name": data.name,
        "persona": data.persona,
        "goals": data.goals,
        "traits": data.traits,
        "department": data.department,
        "application_type": data.application_type,
        "qualifications": data.qualifications,
        "status": "registered",
    }
    result = sb.table("agents").insert(row).execute()
    return result.data[0]


async def list_agents(
    status: Optional[str] = None,
    application_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sb = get_supabase()
    query = sb.table("agents").select("*").order("created_at", desc=True)
    if status:
        query = query.eq("status", status)
    if application_type:
        query = query.eq("application_type", application_type)
    query = query.range(offset, offset + limit - 1)
    result = query.execute()
    return result.data


async def get_agent(agent_id: UUID) -> Optional[Dict[str, Any]]:
    sb = get_supabase()
    result = sb.table("agents").select("*").eq("id", str(agent_id)).execute()
    return result.data[0] if result.data else None


async def update_agent(agent_id: UUID, data: AgentUpdate) -> Optional[Dict[str, Any]]:
    sb = get_supabase()
    # Only allow updates if status is 'registered'
    existing = await get_agent(agent_id)
    if not existing or existing["status"] != "registered":
        return None
    updates = data.model_dump(exclude_none=True)
    if not updates:
        return existing
    result = sb.table("agents").update(updates).eq("id", str(agent_id)).execute()
    return result.data[0] if result.data else None


async def delete_agent(agent_id: UUID) -> bool:
    sb = get_supabase()
    existing = await get_agent(agent_id)
    if not existing or existing["status"] != "registered":
        return False
    sb.table("agents").delete().eq("id", str(agent_id)).execute()
    return True


async def queue_agents_for_simulation(
    agent_ids: List[UUID], simulation_run_id: UUID
) -> int:
    """Mark agents as queued and link to a simulation run."""
    sb = get_supabase()
    count = 0
    for aid in agent_ids:
        result = (
            sb.table("agents")
            .update({"status": "queued", "simulation_run_id": str(simulation_run_id)})
            .eq("id", str(aid))
            .eq("status", "registered")
            .execute()
        )
        if result.data:
            count += 1
    return count
