"""Always-on simulation runner — runs all 4 universities continuously."""

from __future__ import annotations

import asyncio
import logging
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


logger = logging.getLogger(__name__)

UNIVERSITY_TYPES = ["tech_school", "business_school", "legacy_school", "commonwealth"]


def _load_university_config(university_type: str) -> Dict:
    config_path = Path("config/universities") / f"{university_type}.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


class AlwaysOnRunner:
    """Runs all 4 universities as parallel async loops that restart automatically."""

    def __init__(
        self,
        provider: str = "gemini",
        step_interval: int = 60,
        steps_per_cycle: int = 216,
        max_concurrent: int = 2,
    ):
        self.provider = provider
        self.step_interval = step_interval
        self.steps_per_cycle = steps_per_cycle
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._tasks: Dict[str, asyncio.Task] = {}
        self._paused: set[str] = set()
        self._cycle_counts: Dict[str, int] = {}
        self._last_errors: Dict[str, str] = {}
        self._current_run_ids: Dict[str, Optional[str]] = {}
        self._running = False

    async def start(self):
        """Launch a loop task for each university."""
        if self._running:
            return
        self._running = True
        for uni in UNIVERSITY_TYPES:
            if uni not in self._tasks or self._tasks[uni].done():
                self._cycle_counts.setdefault(uni, 0)
                self._current_run_ids[uni] = None
                task = asyncio.create_task(
                    self._run_university_loop(uni), name=f"always-on-{uni}"
                )
                self._tasks[uni] = task
        logger.info("AlwaysOnRunner started for %d universities", len(self._tasks))

    async def stop(self):
        """Cancel all university loops and wait for them to finish."""
        self._running = False
        for name, task in self._tasks.items():
            task.cancel()
        results = await asyncio.gather(*self._tasks.values(), return_exceptions=True)
        for name, result in zip(self._tasks.keys(), results):
            if isinstance(result, Exception) and not isinstance(
                result, asyncio.CancelledError
            ):
                logger.error("Error stopping %s: %s", name, result)
        self._tasks.clear()
        self._paused.clear()
        logger.info("AlwaysOnRunner stopped")

    def pause_university(self, university_type: str) -> bool:
        if university_type not in self._tasks:
            return False
        self._paused.add(university_type)
        return True

    def resume_university(self, university_type: str) -> bool:
        if university_type not in self._paused:
            return False
        self._paused.discard(university_type)
        return True

    def get_status(self) -> Dict[str, Any]:
        universities = {}
        for uni in UNIVERSITY_TYPES:
            task = self._tasks.get(uni)
            if task and not task.done():
                state = "paused" if uni in self._paused else "running"
            else:
                state = "stopped"
            universities[uni] = {
                "state": state,
                "cycles_completed": self._cycle_counts.get(uni, 0),
                "current_run_id": self._current_run_ids.get(uni),
                "last_error": self._last_errors.get(uni),
            }
        return {
            "running": self._running,
            "provider": self.provider,
            "step_interval": self.step_interval,
            "steps_per_cycle": self.steps_per_cycle,
            "universities": universities,
        }

    async def _run_university_loop(self, university_type: str):
        """Infinite loop: create engine -> restore state -> run -> save -> sleep -> repeat."""
        while self._running:
            # Wait if paused
            while university_type in self._paused:
                await asyncio.sleep(1)
                if not self._running:
                    return

            try:
                async with self._semaphore:
                    await self._run_single_cycle(university_type)
                self._cycle_counts[university_type] = (
                    self._cycle_counts.get(university_type, 0) + 1
                )
                self._last_errors.pop(university_type, None)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                error_msg = f"{type(e).__name__}: {e}"
                self._last_errors[university_type] = error_msg
                logger.error(
                    "Cycle failed for %s: %s\n%s",
                    university_type,
                    error_msg,
                    traceback.format_exc(),
                )
                # Wait before retrying on error
                await asyncio.sleep(self.step_interval)
                continue
            finally:
                self._current_run_ids[university_type] = None

            # Pause between cycles
            await asyncio.sleep(self.step_interval)

    async def _run_single_cycle(self, university_type: str):
        """Run one full simulation cycle for a university."""
        from src.agents import (
            SupabaseMemoryStore,
            WorkspaceManager,
            create_agents_from_config,
        )
        from src.core.events import EventBus, SimEvent
        from src.core.game_master import GameMaster
        from src.core.simulation_engine import SimulationEngine
        from src.llm.gateway import LLMGateway
        from src.metrics.coordination_metrics import MetricsTracker
        from src.metrics.molt_dynamics import MoltDynamicsMetrics
        from src.api.models.database import get_supabase
        from src.api.services.simulation_service import _persist_event

        sb = get_supabase()

        # Create DB row for this run
        row = (
            sb.table("simulation_runs")
            .insert(
                {
                    "university_type": university_type,
                    "provider": self.provider,
                    "num_steps": self.steps_per_cycle,
                    "status": "running",
                    "config": {"mode": "always_on"},
                    "started_at": datetime.now(tz=timezone.utc).isoformat(),
                }
            )
            .execute()
        )
        run_id = row.data[0]["id"]
        self._current_run_ids[university_type] = run_id
        logger.info(
            "Starting always-on cycle for %s (run_id=%s)", university_type, run_id[:8]
        )

        # Build engine components
        config = _load_university_config(university_type)
        llm = LLMGateway(provider=self.provider)
        agents = create_agents_from_config(config, llm)
        gm = GameMaster(llm, config)
        success_metric = config.get("success_metric", "research_output")
        metrics = MetricsTracker(success_metric=success_metric)

        event_bus = EventBus()

        async def _handler(event: SimEvent):
            await _persist_event(run_id, event)

        event_bus.subscribe_all(_handler)

        molt_dynamics = MoltDynamicsMetrics()
        workspace_mgr = WorkspaceManager(
            Path("results/workspaces") / f"{university_type}_{run_id[:8]}"
        )

        supabase_store = SupabaseMemoryStore(sb)

        # Restore agent state from previous run
        prev_run_id = supabase_store.get_latest_run_for_university(university_type)
        if prev_run_id and prev_run_id != run_id:
            logger.info(
                "Restoring state from previous run %s for %s",
                prev_run_id[:8],
                university_type,
            )
            saved_states = supabase_store.load_all_agents(prev_run_id)
            if saved_states:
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
                logger.info("Restored %d/%d agents", restored, len(agents))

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

        # Run the cycle
        await engine.run(num_steps=self.steps_per_cycle)

        # Mark completed
        final_metrics = metrics.get_final_metrics()
        final_metrics["messaging_stats"] = engine.message_router.get_stats()
        final_metrics["task_board_stats"] = engine.task_board.get_stats()
        final_metrics["molt_dynamics"] = molt_dynamics.get_summary()
        sb.table("simulation_runs").update(
            {
                "status": "completed",
                "current_step": engine.state.step,
                "final_metrics": final_metrics,
                "completed_at": datetime.now(tz=timezone.utc).isoformat(),
            }
        ).eq("id", run_id).execute()

        logger.info("Completed always-on cycle for %s (run_id=%s)", university_type, run_id[:8])
