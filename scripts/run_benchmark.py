#!/usr/bin/env python
"""Run the full multi-LLM benchmark suite."""

import asyncio
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def main():
    parser = argparse.ArgumentParser(
        description="Run multi-LLM university simulation benchmark"
    )
    parser.add_argument(
        "--providers",
        type=str,
        default="claude,qwen",
        help="Comma-separated list of providers to benchmark",
    )
    parser.add_argument(
        "--universities",
        type=str,
        default="tech_school,business_school,legacy_school,commonwealth",
        help="Comma-separated list of university types",
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=5,
        help="Number of trials per provider/university combination",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=216,
        help="Steps per trial (216 = full 6-month simulation)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="results/benchmark",
        help="Output directory prefix",
    )
    args = parser.parse_args()

    from src.benchmarking.experiment_runner import BenchmarkRunner, BenchmarkConfig
    from src.benchmarking.report_generator import ReportGenerator

    config = BenchmarkConfig(
        providers=args.providers.split(","),
        num_trials=args.trials,
        steps_per_trial=args.steps,
        university_types=args.universities.split(","),
    )

    print("=== University Simulation Benchmark ===")
    print(f"Providers: {config.providers}")
    print(f"Universities: {config.university_types}")
    print(f"Trials per combination: {config.num_trials}")
    print(f"Steps per trial: {config.steps_per_trial}")
    total = (
        len(config.providers)
        * len(config.university_types)
        * config.num_trials
    )
    print(f"Total trials: {total}")
    print()

    runner = BenchmarkRunner(config)
    results = await runner.run_benchmark()

    # Generate reports
    reporter = ReportGenerator(results)

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    json_report = reporter.generate_json_report(
        str(output_dir / "report.json")
    )
    reporter.generate_markdown_report(str(output_dir / "report.md"))

    # Print analysis
    analysis = runner.analyze_results()
    print("\n=== Benchmark Analysis ===")
    for provider, data in analysis.items():
        print(f"\n{provider}:")
        print(f"  Mean cost: ${data['mean_cost']:.2f} +/- ${data['std_cost']:.2f}")
        print(f"  Mean duration: {data['mean_duration']:.1f}s")
        for uni_type, metrics in data.get("metrics_by_university", {}).items():
            print(
                f"  {uni_type}: score={metrics['mean_score']:.2f} "
                f"+/- {metrics['std_score']:.2f}"
            )

    print(f"\nReports saved to {output_dir}/")


if __name__ == "__main__":
    asyncio.run(main())
