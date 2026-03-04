"""
Agent coordination metrics and unified MetricsTracker.

CoordinationMetrics measures how well agents work together.
MetricsTracker aggregates all metric types and provides the
unified interface used by the simulation engine.
"""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING, Any, Dict, List

from .research_metrics import ResearchMetrics, Publication
from .network_metrics import NetworkMetrics
from .prestige_metrics import PrestigeMetrics
from .accessibility_metrics import AccessibilityMetrics

if TYPE_CHECKING:
    from src.agents.base_agent import BaseAgent
    from src.core.game_master import ActionOutcome


class CoordinationMetrics:
    """Measure inter-agent coordination quality."""

    def __init__(self):
        self.successful_collaborations: int = 0
        self.failed_collaborations: int = 0
        self.communication_count: int = 0
        self.conflict_count: int = 0
        self.step_scores: List[float] = []

    def record_collaboration(self, success: bool):
        if success:
            self.successful_collaborations += 1
        else:
            self.failed_collaborations += 1

    def record_communication(self):
        self.communication_count += 1

    def record_conflict(self):
        self.conflict_count += 1

    def compute_coordination_score(self) -> float:
        """Coordination score (0-100)."""
        total = self.successful_collaborations + self.failed_collaborations
        if total == 0:
            return 50.0
        collab_rate = self.successful_collaborations / total
        conflict_penalty = min(self.conflict_count * 2, 30)
        return round(max(0, collab_rate * 100 - conflict_penalty), 2)

    def get_summary(self) -> Dict:
        return {
            "coordination_score": self.compute_coordination_score(),
            "successful_collaborations": self.successful_collaborations,
            "failed_collaborations": self.failed_collaborations,
            "total_communications": self.communication_count,
            "total_conflicts": self.conflict_count,
        }


class MetricsTracker:
    """Unified metrics tracker aggregating all metric types.

    Initialized with a success_metric name that determines which
    metric subsystem is primary for the university type.
    """

    def __init__(self, success_metric: str = "research_output"):
        self.success_metric = success_metric
        self.research = ResearchMetrics()
        self.network = NetworkMetrics()
        self.prestige = PrestigeMetrics()
        self.accessibility = AccessibilityMetrics()
        self.coordination = CoordinationMetrics()

        self.step_history: List[Dict] = []
        self.action_counts: Dict[str, int] = defaultdict(int)

    def record_step(
        self,
        step: int,
        agents: Dict[str, BaseAgent],
        outcomes: List[ActionOutcome],
    ):
        """Record metrics for a single simulation step."""
        step_data: Dict[str, Any] = {"step": step}

        # Count actions and extract effects
        for outcome in outcomes:
            self.action_counts[outcome.action] += 1

            if outcome.success:
                effects = outcome.effects

                # Research effects
                if outcome.action == "write_paper" and effects.get("publication"):
                    pub_data = effects["publication"]
                    pub = Publication(
                        id=f"pub_{step}_{outcome.agent_id[:8]}",
                        authors=pub_data.get("authors", [outcome.agent_id]),
                        quality_score=pub_data.get("quality", 5.0),
                        field=pub_data.get("field", "general"),
                        timestamp=step,
                    )
                    self.research.add_publication(pub)

                if outcome.action == "submit_grant" and effects.get("grant"):
                    self.research.add_grant(
                        outcome.agent_id, effects["grant"]
                    )

                if outcome.action == "file_patent" and effects.get("patent"):
                    self.research.add_patent(effects["patent"])

                # Network effects
                if outcome.action in ("collaborate", "network"):
                    partner = effects.get("partner_id")
                    if partner:
                        self.network.add_connection(
                            outcome.agent_id, partner, "collaboration"
                        )
                    self.coordination.record_collaboration(True)

                # Communication
                if outcome.action in (
                    "advise_student",
                    "meet_advisor",
                    "attend_seminar",
                ):
                    self.coordination.record_communication()

            else:
                if outcome.action in ("collaborate", "network"):
                    self.coordination.record_collaboration(False)

        step_data["action_counts"] = dict(self.action_counts)
        self.step_history.append(step_data)

    def get_current_metrics(self) -> Dict:
        """Get snapshot of all current metrics."""
        return {
            "success_metric": self.success_metric,
            "research": self.research.get_summary(),
            "network": self.network.get_summary(),
            "prestige": self.prestige.get_summary(),
            "accessibility": self.accessibility.get_summary(),
            "coordination": self.coordination.get_summary(),
        }

    def get_final_metrics(self) -> Dict:
        """Get comprehensive final metrics for benchmarking."""
        current = self.get_current_metrics()
        current["total_steps"] = len(self.step_history)
        current["action_distribution"] = dict(self.action_counts)

        # Compute primary score based on university type
        primary_score = self._compute_primary_score()
        current["primary_score"] = primary_score

        return current

    def _compute_primary_score(self) -> float:
        """Compute the primary score for the configured success metric."""
        if self.success_metric == "research_output":
            summary = self.research.get_summary()
            return (
                summary["total_quality_score"] * 0.4
                + summary["total_grants"] * 10 * 0.3
                + summary["total_patents"] * 20 * 0.2
                + summary["total_startups"] * 50 * 0.1
            )
        elif self.success_metric == "network_quality":
            return self.network.compute_network_strength()
        elif self.success_metric == "prestige_maintenance":
            return self.prestige.compute_prestige_score()
        elif self.success_metric == "accessibility":
            return self.accessibility.compute_accessibility_score()
        else:
            return 0.0
