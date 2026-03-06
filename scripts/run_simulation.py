#!/usr/bin/env python
"""Run a single university simulation."""

import asyncio
import argparse
import json
import sys
from pathlib import Path

import yaml

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main():
    parser = argparse.ArgumentParser(
        description="Run a university simulation"
    )
    parser.add_argument(
        "--university",
        type=str,
        default="tech_school",
        choices=["tech_school", "business_school", "legacy_school", "commonwealth"],
        help="University archetype to simulate",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="claude",
        choices=["qwen", "kimi", "gemini", "claude"],
        help="LLM provider to use",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=216,
        help="Number of simulation steps (216 = full 6-month run)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/",
        help="Output directory for results",
    )
    args = parser.parse_args()

    # Load university config
    config_path = Path("config/universities") / f"{args.university}.yaml"
    with open(config_path) as f:
        uni_config = yaml.safe_load(f)

    # Initialize components
    from src.llm.gateway import LLMGateway
    from src.core.simulation_engine import SimulationEngine
    from src.core.game_master import GameMaster
    from src.agents import create_agents_from_config, WorkspaceManager
    from src.metrics import MetricsTracker, MoltDynamicsMetrics

    gateway = LLMGateway(default_provider=args.provider)
    game_master = GameMaster(gateway, uni_config)
    agents = create_agents_from_config(uni_config, gateway)
    metrics = MetricsTracker(uni_config.get("success_metric", "research_output"))

    # Cherry-picked systems (OpenClaw + Moltbook inspired)
    molt_dynamics = MoltDynamicsMetrics()
    workspace_mgr = WorkspaceManager(
        Path(args.output) / "workspaces" / f"{args.university}_{args.provider}"
    )

    engine = SimulationEngine(
        university_config=uni_config,
        agents=agents,
        game_master=game_master,
        llm_gateway=gateway,
        metrics_tracker=metrics,
        molt_dynamics=molt_dynamics,
        workspace_manager=workspace_mgr,
    )

    # Run simulation
    print(f"Starting {args.university} simulation with {args.provider}")
    print(f"  Agents: {len(agents)}")
    print(f"  Steps: {args.steps}")
    print(f"  Features: messaging, task board, molt dynamics, workspaces")
    print()

    await engine.run(num_steps=args.steps)

    # Save results
    results = {
        "config": {
            "university": args.university,
            "provider": args.provider,
            "steps": args.steps,
        },
        "final_metrics": metrics.get_final_metrics(),
        "cost": gateway.get_cost_summary(),
        "messaging_stats": engine.message_router.get_stats(),
        "task_board_stats": engine.task_board.get_stats(),
        "molt_dynamics": molt_dynamics.get_summary(),
    }

    output_path = Path(args.output) / f"{args.university}_{args.provider}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(results, indent=2, default=str))

    print(f"\nResults saved to {output_path}")
    print(f"Total cost: ${gateway.get_cost_summary()['total_cost_usd']:.2f}")
    print(f"Primary score: {metrics.get_final_metrics().get('primary_score', 0):.2f}")
    print(f"Emergence score: {molt_dynamics.compute_emergence_score():.2f}")


if __name__ == "__main__":
    asyncio.run(main())
