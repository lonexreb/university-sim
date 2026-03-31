"""
Main simulation engine with Concordia-inspired Game Master pattern.

Time compression: 6 months real = 6 simulation days
  - 1 simulation step = 4 real hours (36 steps per day)
  - Total: 216 steps = 6 simulated months
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List

from .environment import CampusEnvironment
from .events import EventBus, SimEvent, SimEventType
from .messaging import MessageRouter
from .task_board import TaskBoard

if TYPE_CHECKING:
    from src.agents.base_agent import BaseAgent
    from src.agents.applicant import ApplicantAgent
    from src.agents.supabase_store import SupabaseMemoryStore
    from src.agents.workspace import WorkspaceManager
    from src.llm.gateway import LLMGateway
    from src.metrics.coordination_metrics import MetricsTracker
    from src.metrics.molt_dynamics import MoltDynamicsMetrics

    from .game_master import GameMaster


class TimeScale:
    """6 months compressed to 6 days = 30x compression per day."""

    STEPS_PER_DAY = 36  # Each step = 4 real hours ≈ 3.3 sim days
    DAYS_PER_RUN = 6
    TOTAL_STEPS = STEPS_PER_DAY * DAYS_PER_RUN  # 216 steps = 6 months

    @classmethod
    def step_to_sim_date(cls, step: int, start_date: datetime) -> datetime:
        """Convert simulation step to simulated date."""
        days_elapsed = (step / cls.STEPS_PER_DAY) * 30  # 30 days per sim day
        return start_date + timedelta(days=days_elapsed)


class SimulationPhase(Enum):
    SEMESTER_START = "semester_start"
    MID_SEMESTER = "mid_semester"
    FINALS = "finals"
    APPLICATION_PERIOD = "application_period"
    SUMMER_RESEARCH = "summer_research"
    HIRING_SEASON = "hiring_season"


@dataclass
class SimulationState:
    step: int = 0
    sim_date: datetime = field(default_factory=datetime.now)
    phase: SimulationPhase = SimulationPhase.SEMESTER_START
    events: List[Dict] = field(default_factory=list)


class SimulationEngine:
    """Main simulation loop with Game Master coordination.

    Lifecycle per step:
      1. Update environment for current phase
      2. Inject applicants (during application period)
      3. All agents observe
      4. All agents plan and act (parallelized)
      5. Game Master resolves actions
      6. Update memories and world state
      7. Record metrics
    """

    def __init__(
        self,
        university_config: Dict,
        agents: List[BaseAgent],
        game_master: GameMaster,
        llm_gateway: LLMGateway,
        metrics_tracker: MetricsTracker,
        event_bus: EventBus | None = None,
        molt_dynamics: MoltDynamicsMetrics | None = None,
        workspace_manager: WorkspaceManager | None = None,
        supabase_store: SupabaseMemoryStore | None = None,
        run_id: str | None = None,
    ):
        self.config = university_config
        self.agents: Dict[str, BaseAgent] = {a.id: a for a in agents}
        self.gm = game_master
        self.llm = llm_gateway
        self.metrics = metrics_tracker
        self.environment = CampusEnvironment(university_config)
        self.state = SimulationState()
        self.applicant_queue: List[ApplicantAgent] = []
        self._start_date = datetime.now()
        self.event_bus = event_bus
        self._pause_event: asyncio.Event = asyncio.Event()
        self._pause_event.set()  # Not paused by default
        self._stop_flag: bool = False

        # Cherry-picked systems (OpenClaw + Moltbook inspired)
        self.message_router = MessageRouter()
        self.task_board = TaskBoard()
        self.molt_dynamics = molt_dynamics
        self.workspace_manager = workspace_manager
        self.supabase_store = supabase_store
        self.run_id = run_id

        # Register all agents with the message router
        for agent in agents:
            self.message_router.register_agent(
                agent.id, agent.identity.role, agent.identity.department
            )

    def pause(self):
        """Pause the simulation loop."""
        self._pause_event.clear()

    def resume(self):
        """Resume a paused simulation."""
        self._pause_event.set()

    def stop(self):
        """Signal the simulation loop to stop after the current step."""
        self._stop_flag = True
        self._pause_event.set()  # Unblock if paused so loop can exit

    async def _emit(self, event_type: SimEventType, **kwargs):
        """Emit an event if event_bus is attached."""
        if self.event_bus:
            event = SimEvent(
                event_type=event_type,
                step=self.state.step,
                **kwargs,
            )
            await self.event_bus.emit(event)

    async def run(self, num_steps: int = TimeScale.TOTAL_STEPS):
        """Execute simulation for specified number of steps."""
        self._stop_flag = False

        await self._emit(
            SimEventType.SIMULATION_START,
            data={
                "university": self.config.get("name", "Unknown"),
                "type": self.config.get("type", "generic"),
                "num_steps": num_steps,
                "num_agents": len(self.agents),
            },
        )

        for step in range(self.state.step, self.state.step + num_steps):
            # Pause/stop checks
            await self._pause_event.wait()
            if self._stop_flag:
                break

            self.state.step = step
            self.state.sim_date = TimeScale.step_to_sim_date(
                step, self._start_date
            )
            prev_phase = self.state.phase
            self.state.phase = self._determine_phase(step)

            print(
                f"  Step {step}/{num_steps} | "
                f"Phase: {self.state.phase.value} | "
                f"Sim date: {self.state.sim_date.strftime('%Y-%m-%d')}"
            )

            await self._emit(
                SimEventType.STEP_START,
                data={
                    "phase": self.state.phase.value,
                    "sim_date": self.state.sim_date.isoformat(),
                    "total_steps": num_steps,
                },
            )

            if self.state.phase != prev_phase:
                await self._emit(
                    SimEventType.PHASE_CHANGE,
                    data={
                        "from": prev_phase.value,
                        "to": self.state.phase.value,
                    },
                )

            # 1. Environment updates
            await self._update_environment()

            # 2. Inject applicants during application period
            if self.state.phase == SimulationPhase.APPLICATION_PERIOD:
                await self._process_applicants()

            # 3. Agents observe (includes pending messages from inbox)
            observations = await self._gather_observations()

            # 4. Agents act (actions may include messaging and task board ops)
            actions = await self._execute_agent_actions(observations)

            await self._emit(
                SimEventType.AGENT_ACT,
                data={
                    "action_count": len(actions),
                    "actions": {
                        aid: a.get("action", "unknown")
                        for aid, a in actions.items()
                    },
                },
            )

            # 5. Game Master resolves
            if actions:
                outcomes = await self.gm.resolve_actions(actions, self.state)
            else:
                outcomes = []

            await self._emit(
                SimEventType.GM_RESOLVE,
                data={
                    "outcome_count": len(outcomes),
                    "outcomes": [
                        {
                            "agent_id": o.agent_id,
                            "action": o.action,
                            "success": o.success,
                            "narrative": o.narrative,
                        }
                        for o in outcomes
                    ],
                },
            )

            # 6. Update memories and world state
            await self._process_outcomes(outcomes)

            # 6b. Process inter-agent messages and task board from actions
            self._process_agent_side_effects(actions, outcomes)
            await self._emit_pending_admission_events()

            # 7. Record metrics
            self.metrics.record_step(step, self.agents, outcomes)

            await self._emit(
                SimEventType.METRICS_UPDATE,
                data=self.metrics.get_current_metrics(),
            )

            # Checkpoint every simulated day
            if step > 0 and step % TimeScale.STEPS_PER_DAY == 0:
                await self._checkpoint()

        # Final workspace save
        if self.workspace_manager:
            self.workspace_manager.save_all(self.agents)

        # Final Supabase save
        if self.supabase_store and self.run_id:
            try:
                self.supabase_store.save_all(
                    self.agents, self.run_id, self.state.step
                )
            except Exception as e:
                print(f"  Warning: Final Supabase save failed: {e}")

        final_data = {
            "final_step": self.state.step,
            "stopped": self._stop_flag,
            "metrics": self.metrics.get_final_metrics(),
            "messaging_stats": self.message_router.get_stats(),
            "task_board_stats": self.task_board.get_stats(),
        }
        if self.molt_dynamics:
            final_data["molt_dynamics"] = self.molt_dynamics.get_summary()

        await self._emit(
            SimEventType.SIMULATION_END,
            data=final_data,
        )

    def _determine_phase(self, step: int) -> SimulationPhase:
        """Map step to academic calendar phase."""
        day = step // TimeScale.STEPS_PER_DAY
        if day == 0:
            return SimulationPhase.SEMESTER_START
        elif day in (1, 2):
            return SimulationPhase.MID_SEMESTER
        elif day == 3:
            return SimulationPhase.APPLICATION_PERIOD
        elif day == 4:
            return SimulationPhase.FINALS
        else:
            return SimulationPhase.SUMMER_RESEARCH

    async def _update_environment(self):
        """Update campus environment for current phase."""
        self.environment.update_for_phase(
            self.state.phase.value, self.state.sim_date
        )
        agent_ids = list(self.agents.keys())
        self.environment.generate_random_interactions(
            agent_ids, self.state.phase.value, count=min(10, len(agent_ids) // 5)
        )

    async def _process_applicants(self):
        """Inject queued applicants into the simulation."""
        for applicant in self.applicant_queue:
            self.agents[applicant.id] = applicant
            self.message_router.register_agent(
                applicant.id,
                applicant.identity.role,
                applicant.identity.department,
            )
            await self._emit(
                SimEventType.AGENT_INJECT,
                agent_id=applicant.id,
                agent_name=applicant.identity.name,
                data={
                    "role": applicant.identity.role,
                    "department": applicant.identity.department,
                },
            )
        self.applicant_queue.clear()

    async def inject_applicant(self, applicant: ApplicantAgent):
        """Inject a single applicant mid-simulation (real-time admission)."""
        self.agents[applicant.id] = applicant
        self.message_router.register_agent(
            applicant.id,
            applicant.identity.role,
            applicant.identity.department,
        )
        await self._emit(
            SimEventType.AGENT_INJECT,
            agent_id=applicant.id,
            agent_name=applicant.identity.name,
            data={
                "role": applicant.identity.role,
                "name": applicant.identity.name,
                "department": applicant.identity.department,
                "application_type": getattr(applicant, "application_type", "student"),
            },
        )

        # Notify management agents about the new applicant
        from .messaging import AgentMessage, MessageType

        msg = AgentMessage(
            sender_id=applicant.id,
            message_type=MessageType.BROADCAST,
            content=(
                f"New admission application: {applicant.identity.name} "
                f"is seeking admission as a {getattr(applicant, 'application_type', 'student')}. "
                f"Please review their application."
            ),
            target_role="management",
        )
        self.message_router.send(msg)

        # Also emit admission request event
        await self._emit(
            SimEventType.ADMISSION_REQUEST,
            agent_id=applicant.id,
            agent_name=applicant.identity.name,
            data={
                "applicant_id": applicant.id,
                "name": applicant.identity.name,
                "application_type": getattr(applicant, "application_type", "student"),
                "department": applicant.identity.department,
            },
        )

    async def _gather_observations(self) -> Dict[str, str]:
        """All agents observe their environment + inbox messages (parallelized)."""
        async def _observe(agent_id: str, agent: BaseAgent) -> tuple:
            env_state = self.environment.get_state_for_agent(
                agent_id,
                agent.identity.role,
                agent.identity.department,
            )

            # Inject unread messages into the observation
            unread = self.message_router.get_inbox(agent_id, unread_only=True)
            if unread:
                env_state["messages"] = [
                    {
                        "from": m.sender_id,
                        "type": m.message_type.value,
                        "content": m.content,
                    }
                    for m in unread[:5]  # Cap to avoid prompt bloat
                ]
                self.message_router.mark_read(agent_id)

            # Inject available tasks from the shared board
            available_tasks = self.task_board.get_available_tasks(
                agent_role=agent.identity.role,
                department=agent.identity.department,
            )
            if available_tasks:
                env_state["shared_tasks"] = [
                    {
                        "id": t.id,
                        "title": t.title,
                        "priority": t.priority.value,
                        "creator": t.creator_id,
                    }
                    for t in available_tasks[:3]  # Top 3 by priority
                ]

            obs = await agent.observe(env_state)
            return agent_id, obs

        tasks = [
            _observe(aid, agent) for aid, agent in self.agents.items()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        observations = {}
        for result in results:
            if isinstance(result, tuple):
                observations[result[0]] = result[1]
        return observations

    async def _execute_agent_actions(
        self, observations: Dict[str, str]
    ) -> Dict[str, Dict]:
        """All agents plan and act (parallelized)."""
        async def _plan_and_act(agent_id: str, obs: str) -> tuple:
            agent = self.agents[agent_id]
            plan = await agent.plan(obs)
            action = await agent.act(plan, [])
            return agent_id, action

        tasks = [
            _plan_and_act(aid, obs)
            for aid, obs in observations.items()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        actions = {}
        for result in results:
            if isinstance(result, tuple):
                actions[result[0]] = result[1]
        return actions

    async def _process_outcomes(self, outcomes: list):
        """Update agent memories with action outcomes."""
        for outcome in outcomes:
            agent = self.agents.get(outcome.agent_id)
            if agent:
                await agent.memory.add(
                    f"Action '{outcome.action}': {outcome.narrative}",
                    memory_type="observation",
                )
                # Update world state effects
                for key, value in outcome.effects.items():
                    self.gm.world_state[key] = value

    def _process_agent_side_effects(
        self, actions: Dict[str, Dict], outcomes: list
    ):
        """Process messaging, task board ops, admission decisions, and molt dynamics."""
        from .messaging import AgentMessage, MessageType

        for agent_id, action in actions.items():
            action_type = action.get("action", "none")
            params = action.get("parameters", {})

            # Track in molt dynamics
            if self.molt_dynamics:
                self.molt_dynamics.record_action(agent_id, action_type)

            # Handle message_agent action
            if action_type == "send_message" and params.get("recipient_id"):
                msg = AgentMessage(
                    sender_id=agent_id,
                    recipient_id=params["recipient_id"],
                    message_type=MessageType.DIRECT,
                    content=params.get("content", ""),
                )
                self.message_router.send(msg)
                if self.molt_dynamics:
                    self.molt_dynamics.record_message(agent_id, params["recipient_id"])

            # Handle broadcast action
            if action_type == "broadcast":
                msg = AgentMessage(
                    sender_id=agent_id,
                    message_type=MessageType.BROADCAST,
                    content=params.get("content", ""),
                    target_role=params.get("target_role"),
                    target_department=params.get("target_department"),
                )
                self.message_router.send(msg)

            # Handle post_task action
            if action_type == "post_task" and params.get("title"):
                self.task_board.post_task(
                    creator_id=agent_id,
                    title=params["title"],
                    description=params.get("description", ""),
                    required_role=params.get("required_role"),
                    department=params.get("department"),
                    step=self.state.step,
                )
                if self.molt_dynamics:
                    agent = self.agents.get(agent_id)
                    self.molt_dynamics.record_task_event(
                        "post",
                        creator_role=agent.identity.role if agent else "",
                    )

            # Handle claim_task action
            if action_type == "claim_task" and params.get("task_id"):
                self.task_board.claim_task(params["task_id"], agent_id)

            # Handle complete_task action
            if action_type == "complete_task" and params.get("task_id"):
                self.task_board.complete_task(
                    params["task_id"],
                    agent_id,
                    result=params.get("result"),
                )
                if self.molt_dynamics:
                    task = self.task_board.get_task(params["task_id"])
                    agent = self.agents.get(agent_id)
                    creator = self.agents.get(task.creator_id) if task else None
                    self.molt_dynamics.record_task_event(
                        "complete",
                        creator_role=creator.identity.role if creator else "",
                        assignee_role=agent.identity.role if agent else "",
                    )

            # Handle review_application action (admission decisions)
            if action_type == "review_application":
                applicant_id = params.get("applicant_id", "")
                decision = params.get("decision", "admit")
                reason = params.get("reason", "")
                applicant = self.agents.get(applicant_id)
                if applicant and hasattr(applicant, "status"):
                    applicant.status = "admitted" if decision == "admit" else "rejected"
                # Queue admission decision event for async emission
                if not hasattr(self, "_pending_admission_events"):
                    self._pending_admission_events = []
                self._pending_admission_events.append({
                    "applicant_id": applicant_id,
                    "decision": decision,
                    "reason": reason,
                    "reviewer_id": agent_id,
                })

    async def _emit_pending_admission_events(self):
        """Emit any admission decision events queued during side-effect processing."""
        events = getattr(self, "_pending_admission_events", [])
        for evt in events:
            await self._emit(
                SimEventType.ADMISSION_DECISION,
                data=evt,
            )
        self._pending_admission_events = []

    async def _checkpoint(self):
        """Save simulation state checkpoint."""
        day = self.state.step // TimeScale.STEPS_PER_DAY
        print(f"  --- Checkpoint: Day {day} complete ---")
        # Metrics summary
        summary = self.metrics.get_current_metrics()
        print(f"  Metrics: {json.dumps(summary, indent=2, default=str)}")

        # Save agent workspaces (disk)
        if self.workspace_manager:
            self.workspace_manager.save_all(self.agents)

        # Save agent state to Supabase (cloud persistence)
        if self.supabase_store and self.run_id:
            try:
                self.supabase_store.save_all(
                    self.agents, self.run_id, self.state.step
                )
            except Exception as e:
                print(f"  Warning: Supabase checkpoint failed: {e}")

        checkpoint_data = {"day": day, "metrics": summary}
        checkpoint_data["messaging_stats"] = self.message_router.get_stats()
        checkpoint_data["task_board_stats"] = self.task_board.get_stats()
        if self.molt_dynamics:
            checkpoint_data["emergence_score"] = self.molt_dynamics.compute_emergence_score()

        await self._emit(
            SimEventType.CHECKPOINT,
            data=checkpoint_data,
        )

    def add_applicants(self, applicants: list):
        """Queue applicant agents for injection during application period."""
        self.applicant_queue.extend(applicants)
