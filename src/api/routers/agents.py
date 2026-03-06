"""Agent CRUD endpoints (Moltbook)."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException

from src.api.models.schemas import AgentCreate, AgentResponse, AgentUpdate
from src.api.services import agent_service

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/", response_model=AgentResponse, status_code=201)
async def register_agent(data: AgentCreate):
    """Register a new agent profile in the Moltbook."""
    row = await agent_service.create_agent(data)
    return row


@router.get("/", response_model=list[AgentResponse])
async def list_agents(
    status: Optional[str] = None,
    application_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
):
    """List registered agents with optional filters."""
    return await agent_service.list_agents(status, application_type, limit, offset)


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: UUID):
    """Get a single agent by ID."""
    agent = await agent_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: UUID, data: AgentUpdate):
    """Update an agent (only allowed while status is 'registered')."""
    agent = await agent_service.update_agent(agent_id, data)
    if not agent:
        raise HTTPException(
            status_code=400,
            detail="Agent not found or cannot be updated (not in 'registered' status)",
        )
    return agent


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: UUID):
    """Delete an agent (only allowed while status is 'registered')."""
    ok = await agent_service.delete_agent(agent_id)
    if not ok:
        raise HTTPException(
            status_code=400,
            detail="Agent not found or cannot be deleted (not in 'registered' status)",
        )
