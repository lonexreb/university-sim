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

if TYPE_CHECKING:
    from src.agents.base_agent import BaseAgent
    from src.agents.applicant import ApplicantAgent
    from src.llm.gateway import LLMGateway
    from src.metrics.coordination_metrics import MetricsTracker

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

    async def run(self, num_steps: int = TimeScale.TOTAL_STEPS):
        """Execute simulation for specified number of steps."""
        for step in range(self.state.step, self.state.step + num_steps):
            self.state.step = step
            self.state.sim_date = TimeScale.step_to_sim_date(
                step, self._start_date
            )
            self.state.phase = self._determine_phase(step)

            print(
                f"  Step {step}/{num_steps} | "
                f"Phase: {self.state.phase.value} | "
                f"Sim date: {self.state.sim_date.strftime('%Y-%m-%d')}"
            )

            # 1. Environment updates
            await self._update_environment()

            # 2. Inject applicants during application period
            if self.state.phase == SimulationPhase.APPLICATION_PERIOD:
                await self._process_applicants()

            # 3. Agents observe
            observations = await self._gather_observations()

            # 4. Agents act
            actions = await self._execute_agent_actions(observations)

            # 5. Game Master resolves
            if actions:
                outcomes = await self.gm.resolve_actions(actions, self.state)
            else:
                outcomes = []

            # 6. Update memories and world state
            await self._process_outcomes(outcomes)

            # 7. Record metrics
            self.metrics.record_step(step, self.agents, outcomes)

            # Checkpoint every simulated day
            if step > 0 and step % TimeScale.STEPS_PER_DAY == 0:
                await self._checkpoint()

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
        self.applicant_queue.clear()

    async def _gather_observations(self) -> Dict[str, str]:
        """All agents observe their environment (parallelized)."""
        async def _observe(agent_id: str, agent: BaseAgent) -> tuple:
            env_state = self.environment.get_state_for_agent(
                agent_id,
                agent.identity.role,
                agent.identity.department,
            )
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

    async def _checkpoint(self):
        """Save simulation state checkpoint."""
        day = self.state.step // TimeScale.STEPS_PER_DAY
        print(f"  --- Checkpoint: Day {day} complete ---")
        # Metrics summary
        summary = self.metrics.get_current_metrics()
        print(f"  Metrics: {json.dumps(summary, indent=2, default=str)}")

    def add_applicants(self, applicants: list):
        """Queue applicant agents for injection during application period."""
        self.applicant_queue.extend(applicants)
