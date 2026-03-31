"""Wraps SimulationEngine for web API consumption."""

from __future__ import annotations

import asyncio
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import yaml

from src.agents import create_agents_from_config, ApplicantAgent, AgentIdentity, WorkspaceManager, SupabaseMemoryStore
from src.core.events import EventBus, SimEvent, SimEventType
from src.core.game_master import GameMaster
from src.core.simulation_engine import SimulationEngine
from src.llm.gateway import LLMGateway
from src.metrics.coordination_metrics import MetricsTracker
from src.metrics.molt_dynamics import MoltDynamicsMetrics

from src.api.models.database import get_supabase
from src.api.services.event_broadcaster import manager as ws_manager

# Active simulation engines keyed by run ID
_active_runs: Dict[str, SimulationEngine] = {}


def _load_university_config(university_type: str) -> Dict:
    config_path = Path("config/universities") / f"{university_type}.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def _build_moltbook_applicants(
    agent_rows: List[Dict[str, Any]], llm_gateway: LLMGateway
) -> List[ApplicantAgent]:
    """Convert Moltbook DB rows into ApplicantAgent instances."""
    applicants = []
    for row in agent_rows:
        identity = AgentIdentity(
            name=row["name"],
            role="applicant",
            persona=row["persona"],
            goals=row.get("goals", []),
            traits=row.get("traits", []),
            department=row.get("department"),
        )
        agent = ApplicantAgent(
            identity=identity,
            llm_gateway=llm_gateway,
            application_type=row.get("application_type", "student"),
            qualifications=row.get("qualifications", {}),
            initial_memories=[
                f"I am {row['name']}, applying as a {row.get('application_type', 'student')}.",
            ],
        )
        applicants.append(agent)
        # Update DB row with sim_agent_id mapping
        sb = get_supabase()
        sb.table("agents").update(
            {"sim_agent_id": agent.id, "status": "injected"}
        ).eq("id", row["id"]).execute()
    return applicants


async def _persist_event(run_id: str, event: SimEvent):
    """Save event to Supabase and broadcast to WebSocket clients."""
    sb = get_supabase()
    sb.table("simulation_events").insert({
        "simulation_run_id": run_id,
        "step": event.step,
        "event_type": event.event_type.value,
        "agent_id": event.agent_id,
        "agent_name": event.agent_name,
        "data": event.data,
        "sequence_num": event.sequence_num,
        "timestamp": datetime.fromtimestamp(event.timestamp, tz=timezone.utc).isoformat(),
    }).execute()

    # Also update current_step on the run
    if event.event_type == SimEventType.STEP_START:
        sb.table("simulation_runs").update(
            {"current_step": event.step}
        ).eq("id", run_id).execute()

    # Broadcast to WebSocket clients
    await ws_manager.broadcast(run_id, event)


async def start_simulation(
    run_id: str,
    university_type: str,
    provider: str,
    num_steps: int,
    inject_agent_ids: List[str],
):
    """Run a simulation in the background. Called from a BackgroundTask."""
    sb = get_supabase()

    try:
        # Mark as running
        sb.table("simulation_runs").update({
            "status": "running",
            "started_at": datetime.now(tz=timezone.utc).isoformat(),
        }).eq("id", run_id).execute()

        # Load config
        config = _load_university_config(university_type)
        llm = LLMGateway(provider=provider)
        agents = create_agents_from_config(config, llm)
        gm = GameMaster(llm, config)
        success_metric = config.get("success_metric", "research_output")
        metrics = MetricsTracker(success_metric=success_metric)

        # Set up event bus
        event_bus = EventBus()

        async def _handler(event: SimEvent):
            await _persist_event(run_id, event)

        event_bus.subscribe_all(_handler)

        molt_dynamics = MoltDynamicsMetrics()
        workspace_mgr = WorkspaceManager(
            Path("results/workspaces") / f"{university_type}_{run_id[:8]}"
        )

        # Supabase-backed persistence for agent memory
        supabase_store = SupabaseMemoryStore(sb)

        # Try to restore agent state from a previous run of the same university
        prev_run_id = supabase_store.get_latest_run_for_university(university_type)
        if prev_run_id and prev_run_id != run_id:
            print(f"  Restoring agent state from previous run: {prev_run_id[:8]}")
            saved_states = supabase_store.load_all_agents(prev_run_id)
            if saved_states:
                # Match agents by name (IDs differ between runs)
                name_to_saved = {}
                for state in saved_states.values():
                    identity = state.get("identity", {})
                    if identity.get("name"):
                        name_to_saved[identity["name"]] = state

                restored = 0
                for agent in agents:
                    saved = name_to_saved.get(agent.identity.name)
                    if saved:
                        agent.restore_state(saved)
                        restored += 1
                print(f"  Restored {restored}/{len(agents)} agents from previous state")

        engine = SimulationEngine(
            university_config=config,
            agents=agents,
            game_master=gm,
            llm_gateway=llm,
            metrics_tracker=metrics,
            event_bus=event_bus,
            molt_dynamics=molt_dynamics,
            workspace_manager=workspace_mgr,
            supabase_store=supabase_store,
            run_id=run_id,
        )

        # Inject Moltbook applicants
        if inject_agent_ids:
            agent_rows = []
            for aid in inject_agent_ids:
                row = sb.table("agents").select("*").eq("id", aid).execute()
                if row.data:
                    agent_rows.append(row.data[0])
            if agent_rows:
                applicants = _build_moltbook_applicants(agent_rows, llm)
                engine.add_applicants(applicants)

        _active_runs[run_id] = engine

        # Run simulation
        await engine.run(num_steps=num_steps)

        # Mark completed
        final_metrics = metrics.get_final_metrics()
        final_metrics["messaging_stats"] = engine.message_router.get_stats()
        final_metrics["task_board_stats"] = engine.task_board.get_stats()
        final_metrics["molt_dynamics"] = molt_dynamics.get_summary()
        sb.table("simulation_runs").update({
            "status": "completed",
            "current_step": engine.state.step,
            "final_metrics": final_metrics,
            "completed_at": datetime.now(tz=timezone.utc).isoformat(),
        }).eq("id", run_id).execute()

    except Exception as e:
        sb.table("simulation_runs").update({
            "status": "failed",
            "error_message": f"{type(e).__name__}: {e}\n{traceback.format_exc()}",
            "completed_at": datetime.now(tz=timezone.utc).isoformat(),
        }).eq("id", run_id).execute()
    finally:
        _active_runs.pop(run_id, None)


async def inject_realtime_applicant(
    run_id: str, applicant_data: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Inject an applicant into a running simulation in real-time."""
    engine = _active_runs.get(run_id)
    if not engine:
        return None

    llm = engine.llm
    identity = AgentIdentity(
        name=applicant_data.get("name", "Applicant"),
        role="applicant",
        persona=applicant_data.get("persona", "A new applicant."),
        goals=applicant_data.get("goals", ["Gain admission"]),
        traits=applicant_data.get("traits", ["motivated"]),
        department=applicant_data.get("department"),
    )
    applicant = ApplicantAgent(
        identity=identity,
        llm_gateway=llm,
        application_type=applicant_data.get("application_type", "student"),
        initial_memories=[
            f"I am {identity.name}, applying as a {applicant_data.get('application_type', 'student')}.",
        ],
    )

    await engine.inject_applicant(applicant)

    return {
        "applicant_id": applicant.id,
        "name": identity.name,
        "status": "pending",
    }


def pause_simulation(run_id: str) -> bool:
    engine = _active_runs.get(run_id)
    if engine:
        engine.pause()
        sb = get_supabase()
        sb.table("simulation_runs").update({"status": "paused"}).eq("id", run_id).execute()
        return True
    return False


def resume_simulation(run_id: str) -> bool:
    engine = _active_runs.get(run_id)
    if engine:
        engine.resume()
        sb = get_supabase()
        sb.table("simulation_runs").update({"status": "running"}).eq("id", run_id).execute()
        return True
    return False


def stop_simulation(run_id: str) -> bool:
    engine = _active_runs.get(run_id)
    if engine:
        engine.stop()
        return True
    return False


async def get_simulation(run_id: str) -> Optional[Dict[str, Any]]:
    sb = get_supabase()
    result = sb.table("simulation_runs").select("*").eq("id", run_id).execute()
    return result.data[0] if result.data else None


async def list_simulations(
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    sb = get_supabase()
    query = sb.table("simulation_runs").select("*").order("created_at", desc=True)
    if status:
        query = query.eq("status", status)
    query = query.range(offset, offset + limit - 1)
    result = query.execute()
    return result.data


async def get_simulation_events(
    run_id: str,
    limit: int = 100,
    offset: int = 0,
    event_type: Optional[str] = None,
) -> List[Dict[str, Any]]:
    sb = get_supabase()
    query = (
        sb.table("simulation_events")
        .select("*")
        .eq("simulation_run_id", run_id)
        .order("sequence_num")
    )
    if event_type:
        query = query.eq("event_type", event_type)
    query = query.range(offset, offset + limit - 1)
    result = query.execute()
    return result.data
