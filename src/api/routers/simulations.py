"""Simulation management endpoints."""

from __future__ import annotations

import asyncio
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from src.api.models.database import get_supabase
from src.api.models.schemas import (
    SimulationCreate,
    SimulationEventResponse,
    SimulationResponse,
)
from src.api.services import agent_service, simulation_service

router = APIRouter(prefix="/api/simulations", tags=["simulations"])


@router.post("/", response_model=SimulationResponse, status_code=201)
async def start_simulation(data: SimulationCreate, background_tasks: BackgroundTasks):
    """Create and start a new simulation run."""
    sb = get_supabase()
    row = sb.table("simulation_runs").insert({
        "university_type": data.university_type,
        "provider": data.provider,
        "num_steps": data.num_steps,
        "status": "pending",
        "config": {"inject_agent_ids": [str(a) for a in data.inject_agent_ids]},
    }).execute()
    run = row.data[0]
    run_id = run["id"]

    # Queue selected Moltbook agents
    if data.inject_agent_ids:
        await agent_service.queue_agents_for_simulation(
            data.inject_agent_ids, UUID(run_id)
        )

    # Launch simulation in background
    inject_ids = [str(a) for a in data.inject_agent_ids]
    background_tasks.add_task(
        _run_simulation_wrapper,
        run_id,
        data.university_type,
        data.provider,
        data.num_steps,
        inject_ids,
    )

    return run


async def _run_simulation_wrapper(
    run_id: str,
    university_type: str,
    provider: str,
    num_steps: int,
    inject_agent_ids: list[str],
):
    """Wrapper to run async simulation_service.start_simulation."""
    await simulation_service.start_simulation(
        run_id, university_type, provider, num_steps, inject_agent_ids
    )


@router.get("/", response_model=list[SimulationResponse])
async def list_simulations(
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
):
    """List simulation runs."""
    return await simulation_service.list_simulations(status, limit, offset)


@router.get("/{run_id}", response_model=SimulationResponse)
async def get_simulation(run_id: UUID):
    """Get simulation run details."""
    run = await simulation_service.get_simulation(str(run_id))
    if not run:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return run


@router.post("/{run_id}/pause")
async def pause_simulation(run_id: UUID):
    """Pause a running simulation."""
    ok = simulation_service.pause_simulation(str(run_id))
    if not ok:
        raise HTTPException(status_code=400, detail="Simulation not running or not found")
    return {"status": "paused"}


@router.post("/{run_id}/resume")
async def resume_simulation(run_id: UUID):
    """Resume a paused simulation."""
    ok = simulation_service.resume_simulation(str(run_id))
    if not ok:
        raise HTTPException(status_code=400, detail="Simulation not paused or not found")
    return {"status": "running"}


@router.post("/{run_id}/stop")
async def stop_simulation(run_id: UUID):
    """Stop a running simulation."""
    ok = simulation_service.stop_simulation(str(run_id))
    if not ok:
        raise HTTPException(status_code=400, detail="Simulation not running or not found")
    return {"status": "stopping"}


class AdmissionRequest(BaseModel):
    name: str
    persona: str = ""
    goals: list[str] = []
    traits: list[str] = []
    department: str = "CS"
    application_type: str = "student"


@router.post("/{run_id}/admit")
async def admit_applicant(run_id: UUID, data: AdmissionRequest):
    """Submit a new applicant to a running simulation (real-time admission)."""
    result = await simulation_service.inject_realtime_applicant(
        str(run_id), data.model_dump()
    )
    if not result:
        raise HTTPException(status_code=400, detail="Simulation not running or not found")
    return result


@router.get("/{run_id}/events", response_model=list[SimulationEventResponse])
async def get_simulation_events(
    run_id: UUID,
    limit: int = 100,
    offset: int = 0,
    event_type: Optional[str] = None,
):
    """Get paginated simulation events (for replay)."""
    return await simulation_service.get_simulation_events(
        str(run_id), limit, offset, event_type
    )
