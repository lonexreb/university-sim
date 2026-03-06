"""Pydantic request/response models for the API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ── Agents (Moltbook) ──────────────────────────────────────────────

class AgentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    persona: str = Field(..., min_length=10, max_length=2000)
    goals: List[str] = Field(default_factory=list, max_length=10)
    traits: List[str] = Field(default_factory=list, max_length=20)
    department: Optional[str] = None
    application_type: str = Field(default="student", pattern=r"^(student|faculty|staff)$")
    qualifications: Dict[str, Any] = Field(default_factory=dict)


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    persona: Optional[str] = Field(None, min_length=10, max_length=2000)
    goals: Optional[List[str]] = None
    traits: Optional[List[str]] = None
    department: Optional[str] = None
    application_type: Optional[str] = Field(None, pattern=r"^(student|faculty|staff)$")
    qualifications: Optional[Dict[str, Any]] = None


class AgentResponse(BaseModel):
    id: UUID
    name: str
    persona: str
    goals: List[str]
    traits: List[str]
    department: Optional[str]
    application_type: str
    qualifications: Dict[str, Any]
    status: str
    sim_agent_id: Optional[str]
    simulation_run_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime


# ── Simulations ─────────────────────────────────────────────────────

class SimulationCreate(BaseModel):
    university_type: str = Field(..., pattern=r"^(tech_school|business_school|legacy_school|commonwealth)$")
    provider: str = Field(default="qwen", pattern=r"^(qwen|kimi|gemini|claude)$")
    num_steps: int = Field(default=36, ge=1, le=216)
    inject_agent_ids: List[UUID] = Field(
        default_factory=list,
        description="Moltbook agent IDs to inject as applicants",
    )


class SimulationResponse(BaseModel):
    id: UUID
    university_type: str
    provider: str
    num_steps: int
    status: str
    current_step: int
    config: Dict[str, Any]
    final_metrics: Optional[Dict[str, Any]]
    cost_summary: Optional[Dict[str, Any]]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime


class SimulationEventResponse(BaseModel):
    id: int
    simulation_run_id: UUID
    step: int
    event_type: str
    agent_id: Optional[str]
    agent_name: Optional[str]
    data: Dict[str, Any]
    sequence_num: int
    timestamp: datetime
