"""
Report generator for benchmark results.

Produces structured JSON and human-readable markdown reports
comparing LLM provider performance across university types.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .experiment_runner import TrialResult
from .statistical_analysis import StatisticalAnalysis


class ReportGenerator:
    """Generate benchmark reports from trial results."""

    def __init__(self, results: List[TrialResult]):
        self.results = results
        self.stats = StatisticalAnalysis()

    def generate_json_report(self, output_path: str) -> Dict:
        """Generate a structured JSON report."""
        providers = list({r.provider for r in self.results})
        uni_types = list({r.university_type for r in self.results})

        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_trials": len(self.results),
                "providers": providers,
                "university_types": uni_types,
            },
            "cost_summary": self._cost_summary(),
            "performance_by_university": {},
            "provider_rankings": {},
            "pairwise_comparisons": [],
        }

        # Performance by university type
        for uni_type in uni_types:
            scores_by_provider: Dict[str, List[float]] = {}
            for provider in providers:
                scores = [
                    r.final_metrics.get("primary_score", 0)
                    for r in self.results
                    if r.provider == provider and r.university_type == uni_type
                ]
                scores_by_provider[provider] = scores

            report["performance_by_university"][uni_type] = {
                "rankings": self.stats.rank_providers(scores_by_provider)
            }

            # Pairwise comparisons
            for i, p1 in enumerate(providers):
                for p2 in providers[i + 1 :]:
                    comparison = self.stats.compare_providers(
                        scores_by_provider.get(p1, []),
                        scores_by_provider.get(p2, []),
                        p1,
                        p2,
                    )
                    comparison["university_type"] = uni_type
                    report["pairwise_comparisons"].append(comparison)

        # Overall rankings
        overall_by_provider: Dict[str, List[float]] = {}
        for provider in providers:
            overall_by_provider[provider] = [
                r.final_metrics.get("primary_score", 0)
                for r in self.results
                if r.provider == provider
            ]
        report["provider_rankings"] = self.stats.rank_providers(
            overall_by_provider
        )

        # Write report
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, default=str))

        return report

    def generate_markdown_report(self, output_path: str) -> str:
        """Generate a human-readable markdown report."""
        providers = sorted({r.provider for r in self.results})
        uni_types = sorted({r.university_type for r in self.results})

        lines = [
            "# University Simulation Benchmark Report",
            f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"\n## Overview",
            f"- **Providers tested:** {', '.join(providers)}",
            f"- **University types:** {', '.join(uni_types)}",
            f"- **Total trials:** {len(self.results)}",
            "",
        ]

        # Cost summary
        lines.append("## Cost Summary\n")
        lines.append("| Provider | Total Cost | Avg Cost/Trial |")
        lines.append("|----------|-----------|---------------|")
        for provider in providers:
            trials = [r for r in self.results if r.provider == provider]
            total_cost = sum(r.cost_usd for r in trials)
            avg_cost = total_cost / max(len(trials), 1)
            lines.append(
                f"| {provider} | ${total_cost:.2f} | ${avg_cost:.2f} |"
            )
        lines.append("")

        # Performance by university type
        for uni_type in uni_types:
            lines.append(f"## {uni_type.replace('_', ' ').title()}\n")
            lines.append("| Provider | Mean Score | Std Dev | 95% CI |")
            lines.append("|----------|-----------|---------|--------|")

            scores_by_provider: Dict[str, List[float]] = {}
            for provider in providers:
                scores = [
                    r.final_metrics.get("primary_score", 0)
                    for r in self.results
                    if r.provider == provider and r.university_type == uni_type
                ]
                scores_by_provider[provider] = scores

            rankings = self.stats.rank_providers(scores_by_provider)
            for rank in rankings:
                lines.append(
                    f"| {rank['provider']} | {rank['mean_score']:.2f} | "
                    f"{rank['std']:.2f} | {rank['ci_95']} |"
                )
            lines.append("")

        content = "\n".join(lines)

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

        return content

    def _cost_summary(self) -> Dict:
        """Summarize costs by provider."""
        providers = {r.provider for r in self.results}
        summary = {}
        for provider in providers:
            trials = [r for r in self.results if r.provider == provider]
            costs = [r.cost_usd for r in trials]
            summary[provider] = {
                "total_cost_usd": round(sum(costs), 2),
                "avg_cost_per_trial": round(sum(costs) / max(len(costs), 1), 2),
                "num_trials": len(trials),
            }
        return summary
