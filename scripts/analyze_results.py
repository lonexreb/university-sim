#!/usr/bin/env python
"""Analyze previously saved benchmark results."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main():
    parser = argparse.ArgumentParser(
        description="Analyze saved benchmark results"
    )
    parser.add_argument(
        "results_file",
        type=str,
        help="Path to benchmark_checkpoint.json or report.json",
    )
    parser.add_argument(
        "--format",
        type=str,
        default="summary",
        choices=["summary", "detailed", "csv"],
        help="Output format",
    )
    args = parser.parse_args()

    results_path = Path(args.results_file)
    if not results_path.exists():
        print(f"Error: {results_path} not found")
        sys.exit(1)

    data = json.loads(results_path.read_text())

    if args.format == "summary":
        print_summary(data)
    elif args.format == "detailed":
        print(json.dumps(data, indent=2))
    elif args.format == "csv":
        print_csv(data)


def print_summary(data):
    """Print a human-readable summary."""
    if isinstance(data, list):
        # Checkpoint format
        print(f"Total trials: {len(data)}")
        providers = {r["provider"] for r in data}
        uni_types = {r["university_type"] for r in data}

        for provider in sorted(providers):
            trials = [r for r in data if r["provider"] == provider]
            costs = [r["cost_usd"] for r in trials]
            print(f"\n{provider}:")
            print(f"  Trials: {len(trials)}")
            print(f"  Total cost: ${sum(costs):.2f}")
            print(f"  Avg cost/trial: ${sum(costs) / len(costs):.2f}")

            for uni_type in sorted(uni_types):
                uni_trials = [
                    r for r in trials if r["university_type"] == uni_type
                ]
                if uni_trials:
                    scores = [
                        r.get("final_metrics", {}).get("primary_score", 0)
                        for r in uni_trials
                    ]
                    print(
                        f"  {uni_type}: "
                        f"mean={sum(scores) / len(scores):.2f}, "
                        f"n={len(scores)}"
                    )
    elif isinstance(data, dict):
        # Report format
        if "metadata" in data:
            meta = data["metadata"]
            print(f"Benchmark Report ({meta.get('generated_at', 'unknown')})")
            print(f"Providers: {meta.get('providers', [])}")
            print(f"Total trials: {meta.get('total_trials', 0)}")

        if "provider_rankings" in data:
            print("\nOverall Rankings:")
            for rank in data["provider_rankings"]:
                print(
                    f"  #{rank['rank']} {rank['provider']}: "
                    f"score={rank['mean_score']:.2f} "
                    f"(+/- {rank['std']:.2f})"
                )


def print_csv(data):
    """Print results in CSV format."""
    print("provider,university_type,trial,primary_score,cost_usd,duration_s")

    if isinstance(data, list):
        for r in data:
            score = r.get("final_metrics", {}).get("primary_score", 0)
            print(
                f"{r['provider']},"
                f"{r['university_type']},"
                f"{r.get('trial_num', 0)},"
                f"{score:.4f},"
                f"{r.get('cost_usd', 0):.4f},"
                f"{r.get('duration_seconds', 0):.1f}"
            )


if __name__ == "__main__":
    main()
