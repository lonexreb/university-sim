"""
Multi-LLM benchmark runner with statistical analysis.

Runs identical simulations across different LLM providers
and university types, collecting metrics for comparison.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import yaml


@dataclass
class BenchmarkConfig:
    """Configuration for a benchmark run."""

    providers: List[str]
    num_trials: int = 5
    steps_per_trial: int = 216  # Full 6-month simulation
    university_types: Optional[List[str]] = None

    def __post_init__(self):
        if self.university_types is None:
            self.university_types = [
                "tech_school",
                "business_school",
                "legacy_school",
                "commonwealth",
            ]


@dataclass
class TrialResult:
    """Result of a single simulation trial."""

    provider: str
    university_type: str
    trial_num: int
    final_metrics: Dict
    cost_usd: float
    duration_seconds: float
    step_metrics: List[Dict] = field(default_factory=list)


class BenchmarkRunner:
    """Run comparative benchmarks across LLM providers.

    Supports parallel execution with configurable concurrency via
    asyncio.Semaphore, inspired by OpenClaw Agent Teams' task
    dependency model. Trials for different university types run
    concurrently; trials for the same provider are grouped to avoid
    API rate-limit contention.
    """

    def __init__(self, config: BenchmarkConfig, max_concurrent: int = 4):
        self.config = config
        self.max_concurrent = max_concurrent
        self.results: List[TrialResult] = []
        self._lock = asyncio.Lock()

    async def run_benchmark(self) -> List[TrialResult]:
        """Execute the full benchmark suite with parallel trials."""
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def _throttled_trial(provider, uni_type, trial):
            async with semaphore:
                print(
                    f"\n=== Running: {provider} / {uni_type} / "
                    f"trial {trial + 1}/{self.config.num_trials} ==="
                )
                result = await self._run_single_trial(provider, uni_type, trial)
                async with self._lock:
                    self.results.append(result)
                    self._save_checkpoint()
                return result

        # Group by provider to avoid rate-limit issues, parallelize within
        for provider in self.config.providers:
            tasks = [
                _throttled_trial(provider, uni_type, trial)
                for uni_type in self.config.university_types
                for trial in range(self.config.num_trials)
            ]
            await asyncio.gather(*tasks, return_exceptions=True)

        return self.results

    async def run_benchmark_sequential(self) -> List[TrialResult]:
        """Execute the full benchmark suite sequentially (original behavior)."""
        for provider in self.config.providers:
            for uni_type in self.config.university_types:
                for trial in range(self.config.num_trials):
                    print(
                        f"\n=== Running: {provider} / {uni_type} / "
                        f"trial {trial + 1}/{self.config.num_trials} ==="
                    )
                    result = await self._run_single_trial(
                        provider, uni_type, trial
                    )
                    self.results.append(result)
                    self._save_checkpoint()

        return self.results

    async def _run_single_trial(
        self,
        provider: str,
        uni_type: str,
        trial_num: int,
    ) -> TrialResult:
        """Run a single simulation trial with a specific provider."""
        from src.llm.gateway import LLMGateway
        from src.core.simulation_engine import SimulationEngine
        from src.core.game_master import GameMaster
        from src.agents import create_agents_from_config
        from src.metrics import MetricsTracker

        # Initialize with specific provider (no fallback for fair comparison)
        gateway = LLMGateway(
            default_provider=provider, enable_fallback=False
        )

        # Load university config
        config = self._load_university_config(uni_type)

        # Create simulation components
        game_master = GameMaster(gateway, config)
        agents = create_agents_from_config(config, gateway)
        metrics = MetricsTracker(config.get("success_metric", "research_output"))

        engine = SimulationEngine(
            university_config=config,
            agents=agents,
            game_master=game_master,
            llm_gateway=gateway,
            metrics_tracker=metrics,
        )

        # Run the simulation
        start_time = time.time()
        await engine.run(num_steps=self.config.steps_per_trial)
        duration = time.time() - start_time

        return TrialResult(
            provider=provider,
            university_type=uni_type,
            trial_num=trial_num,
            final_metrics=metrics.get_final_metrics(),
            cost_usd=gateway.get_cost_summary()["total_cost_usd"],
            duration_seconds=duration,
            step_metrics=metrics.step_history,
        )

    def _load_university_config(self, uni_type: str) -> Dict:
        """Load a university configuration YAML."""
        config_path = Path("config/universities") / f"{uni_type}.yaml"
        with open(config_path) as f:
            return yaml.safe_load(f)

    def _save_checkpoint(self):
        """Save intermediate results."""
        output_path = Path("results/benchmark_checkpoint.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        serializable = []
        for r in self.results:
            serializable.append(
                {
                    "provider": r.provider,
                    "university_type": r.university_type,
                    "trial_num": r.trial_num,
                    "cost_usd": r.cost_usd,
                    "duration_seconds": r.duration_seconds,
                    "final_metrics": r.final_metrics,
                }
            )

        output_path.write_text(json.dumps(serializable, indent=2, default=str))

    def analyze_results(self) -> Dict:
        """Statistical analysis of benchmark results."""
        analysis: Dict = {}

        for provider in self.config.providers:
            provider_results = [
                r for r in self.results if r.provider == provider
            ]

            costs = [r.cost_usd for r in provider_results]
            durations = [r.duration_seconds for r in provider_results]

            analysis[provider] = {
                "mean_cost": float(np.mean(costs)) if costs else 0,
                "std_cost": float(np.std(costs)) if costs else 0,
                "mean_duration": float(np.mean(durations)) if durations else 0,
                "metrics_by_university": {},
            }

            for uni_type in self.config.university_types:
                uni_results = [
                    r
                    for r in provider_results
                    if r.university_type == uni_type
                ]
                scores = [
                    r.final_metrics.get("primary_score", 0)
                    for r in uni_results
                ]

                if scores:
                    analysis[provider]["metrics_by_university"][uni_type] = {
                        "mean_score": float(np.mean(scores)),
                        "std_score": float(np.std(scores)),
                        "min_score": float(np.min(scores)),
                        "max_score": float(np.max(scores)),
                    }

        return analysis
