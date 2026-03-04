"""
Accessibility metrics for commonwealth/state university simulations.

Tracks enrollment demographics, affordability, graduation rates,
and diversity indicators.
"""

from __future__ import annotations

from typing import Dict, List


class AccessibilityMetrics:
    """Track accessibility and inclusion indicators."""

    def __init__(self):
        self.enrollment_total: int = 0
        self.in_state_enrollment: int = 0
        self.first_generation_count: int = 0
        self.pell_recipients: int = 0
        self.graduation_count: int = 0
        self.total_enrolled_over_time: int = 0
        self.average_tuition: float = 0.0
        self.average_aid: float = 0.0
        self.demographic_breakdown: Dict[str, int] = {}

    def update_enrollment(
        self,
        total: int,
        in_state: int,
        first_gen: int,
        pell: int,
    ):
        """Update enrollment demographics."""
        self.enrollment_total = total
        self.in_state_enrollment = in_state
        self.first_generation_count = first_gen
        self.pell_recipients = pell

    def record_graduation(self, count: int):
        """Record graduates."""
        self.graduation_count += count
        self.total_enrolled_over_time += count

    def update_affordability(self, tuition: float, average_aid: float):
        """Update tuition and aid figures."""
        self.average_tuition = tuition
        self.average_aid = average_aid

    def update_demographics(self, breakdown: Dict[str, int]):
        """Update demographic breakdown."""
        self.demographic_breakdown = breakdown

    def compute_diversity_index(self) -> float:
        """Simpson's diversity index based on demographic breakdown."""
        total = sum(self.demographic_breakdown.values())
        if total < 2:
            return 0.0
        index = 1.0 - sum(
            (n / total) ** 2 for n in self.demographic_breakdown.values()
        )
        return round(index, 4)

    def compute_affordability_score(self) -> float:
        """Affordability as aid-to-tuition ratio (0-100)."""
        if self.average_tuition <= 0:
            return 100.0
        ratio = self.average_aid / self.average_tuition
        return round(min(ratio * 100, 100.0), 2)

    def compute_accessibility_score(self) -> float:
        """Composite accessibility score (0-100)."""
        total = max(self.enrollment_total, 1)

        # In-state enrollment (0-35)
        in_state_pct = self.in_state_enrollment / total
        in_state_score = in_state_pct * 35

        # Diversity (0-25)
        diversity_score = self.compute_diversity_index() * 25

        # Graduation rate (0-20)
        if self.total_enrolled_over_time > 0:
            grad_rate = self.graduation_count / self.total_enrolled_over_time
        else:
            grad_rate = 0.0
        grad_score = min(grad_rate, 1.0) * 20

        # Affordability (0-20)
        afford_score = self.compute_affordability_score() / 100 * 20

        return round(
            in_state_score + diversity_score + grad_score + afford_score, 2
        )

    def get_summary(self) -> Dict:
        """Aggregate accessibility metrics."""
        total = max(self.enrollment_total, 1)
        return {
            "accessibility_score": self.compute_accessibility_score(),
            "enrollment_total": self.enrollment_total,
            "in_state_pct": round(self.in_state_enrollment / total, 4),
            "first_gen_pct": round(self.first_generation_count / total, 4),
            "pell_pct": round(self.pell_recipients / total, 4),
            "diversity_index": self.compute_diversity_index(),
            "affordability_score": self.compute_affordability_score(),
            "graduation_count": self.graduation_count,
        }
