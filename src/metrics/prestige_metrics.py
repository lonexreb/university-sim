"""
Prestige metrics for legacy/traditional university simulations.

Tracks rankings, faculty awards, selectivity, and endowment indicators.
"""

from __future__ import annotations

from dataclasses import field
from typing import Dict, List


class PrestigeMetrics:
    """Track prestige and reputation indicators."""

    def __init__(self):
        self.faculty_awards: List[Dict] = []
        self.rankings_history: List[float] = []
        self.acceptance_rate: float = 0.15  # 15% default
        self.yield_rate: float = 0.65  # 65% of admitted enroll
        self.endowment_value: float = 0.0
        self.endowment_history: List[float] = []
        self.annual_giving: float = 0.0
        self.alumni_participation_rate: float = 0.0

    def add_faculty_award(self, award: Dict):
        """Record a faculty award or honor."""
        self.faculty_awards.append(award)

    def update_rankings(self, position: float):
        """Record a rankings update (lower is better)."""
        self.rankings_history.append(position)

    def update_selectivity(self, applicants: int, admitted: int, enrolled: int):
        """Update acceptance and yield rates."""
        if applicants > 0:
            self.acceptance_rate = admitted / applicants
        if admitted > 0:
            self.yield_rate = enrolled / admitted

    def update_endowment(self, value: float, annual_giving: float):
        """Update endowment figures."""
        self.endowment_value = value
        self.endowment_history.append(value)
        self.annual_giving = annual_giving

    def compute_prestige_score(self) -> float:
        """Composite prestige score (0-100)."""
        # Rankings component (lower is better, normalize to 0-25)
        if self.rankings_history:
            latest_rank = self.rankings_history[-1]
            rank_score = max(0, 25 - latest_rank * 0.25)
        else:
            rank_score = 12.5

        # Awards component (0-25)
        award_score = min(len(self.faculty_awards) * 5, 25)

        # Selectivity component (0-25, lower acceptance = higher prestige)
        selectivity_score = max(0, 25 * (1 - self.acceptance_rate))

        # Endowment component (0-25)
        endowment_score = min(self.endowment_value / 1e9 * 25, 25)

        return round(
            rank_score + award_score + selectivity_score + endowment_score, 2
        )

    def get_summary(self) -> Dict:
        """Aggregate prestige metrics."""
        return {
            "prestige_score": self.compute_prestige_score(),
            "faculty_awards": len(self.faculty_awards),
            "latest_ranking": (
                self.rankings_history[-1] if self.rankings_history else None
            ),
            "acceptance_rate": round(self.acceptance_rate, 4),
            "yield_rate": round(self.yield_rate, 4),
            "endowment_value": self.endowment_value,
            "annual_giving": self.annual_giving,
        }
