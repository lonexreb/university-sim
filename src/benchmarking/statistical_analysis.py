"""
Statistical analysis utilities for benchmark results.

Provides significance testing, effect sizes, and confidence intervals
for comparing LLM provider performance.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np


class StatisticalAnalysis:
    """Statistical analysis for benchmark comparisons."""

    @staticmethod
    def compare_providers(
        scores_a: List[float],
        scores_b: List[float],
        provider_a: str = "A",
        provider_b: str = "B",
    ) -> Dict:
        """Compare two providers using Welch's t-test approximation."""
        n_a, n_b = len(scores_a), len(scores_b)
        if n_a < 2 or n_b < 2:
            return {
                "comparison": f"{provider_a} vs {provider_b}",
                "error": "Insufficient data (need at least 2 samples each)",
            }

        mean_a, mean_b = np.mean(scores_a), np.mean(scores_b)
        var_a, var_b = np.var(scores_a, ddof=1), np.var(scores_b, ddof=1)

        # Welch's t-test
        se = np.sqrt(var_a / n_a + var_b / n_b)
        if se == 0:
            t_stat = 0.0
        else:
            t_stat = (mean_a - mean_b) / se

        # Degrees of freedom (Welch-Satterthwaite)
        if var_a == 0 and var_b == 0:
            df = n_a + n_b - 2
        else:
            num = (var_a / n_a + var_b / n_b) ** 2
            denom = (var_a / n_a) ** 2 / (n_a - 1) + (
                var_b / n_b
            ) ** 2 / (n_b - 1)
            df = num / max(denom, 1e-10)

        # Cohen's d effect size
        pooled_std = np.sqrt(
            ((n_a - 1) * var_a + (n_b - 1) * var_b) / (n_a + n_b - 2)
        )
        if pooled_std == 0:
            cohens_d = 0.0
        else:
            cohens_d = (mean_a - mean_b) / pooled_std

        return {
            "comparison": f"{provider_a} vs {provider_b}",
            "mean_a": round(float(mean_a), 4),
            "mean_b": round(float(mean_b), 4),
            "difference": round(float(mean_a - mean_b), 4),
            "t_statistic": round(float(t_stat), 4),
            "degrees_of_freedom": round(float(df), 2),
            "cohens_d": round(float(cohens_d), 4),
            "effect_size": _interpret_cohens_d(cohens_d),
            "n_a": n_a,
            "n_b": n_b,
        }

    @staticmethod
    def compute_confidence_interval(
        scores: List[float],
        confidence: float = 0.95,
    ) -> Tuple[float, float]:
        """Compute confidence interval using t-distribution approximation."""
        n = len(scores)
        if n < 2:
            mean = np.mean(scores) if scores else 0
            return (float(mean), float(mean))

        mean = np.mean(scores)
        se = np.std(scores, ddof=1) / np.sqrt(n)

        # Approximate t-critical value for common confidence levels
        t_crit_map = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}
        t_crit = t_crit_map.get(confidence, 1.96)

        margin = t_crit * se
        return (round(float(mean - margin), 4), round(float(mean + margin), 4))

    @staticmethod
    def rank_providers(
        results_by_provider: Dict[str, List[float]],
    ) -> List[Dict]:
        """Rank providers by mean score with confidence intervals."""
        rankings = []
        for provider, scores in results_by_provider.items():
            if not scores:
                continue
            ci = StatisticalAnalysis.compute_confidence_interval(scores)
            rankings.append(
                {
                    "provider": provider,
                    "mean_score": round(float(np.mean(scores)), 4),
                    "std": round(float(np.std(scores, ddof=1)), 4) if len(scores) > 1 else 0,
                    "ci_95": ci,
                    "n_trials": len(scores),
                }
            )

        rankings.sort(key=lambda x: x["mean_score"], reverse=True)
        for i, r in enumerate(rankings):
            r["rank"] = i + 1

        return rankings


def _interpret_cohens_d(d: float) -> str:
    """Interpret Cohen's d effect size."""
    d = abs(d)
    if d < 0.2:
        return "negligible"
    elif d < 0.5:
        return "small"
    elif d < 0.8:
        return "medium"
    else:
        return "large"
