"""Tests for all metrics modules."""

import pytest

from src.metrics.research_metrics import ResearchMetrics, Publication
from src.metrics.network_metrics import NetworkMetrics
from src.metrics.prestige_metrics import PrestigeMetrics
from src.metrics.accessibility_metrics import AccessibilityMetrics
from src.metrics.coordination_metrics import CoordinationMetrics, MetricsTracker


class TestResearchMetrics:
    def test_add_publication(self):
        rm = ResearchMetrics()
        pub = Publication(
            id="pub1",
            authors=["a1", "a2"],
            quality_score=8.0,
            field="CS",
            timestamp=1.0,
        )
        rm.add_publication(pub)
        assert len(rm.publications) == 1
        assert rm.collaborations.has_edge("a1", "a2")

    def test_fss_computation(self):
        rm = ResearchMetrics()
        rm.add_publication(
            Publication("p1", ["a1", "a2"], 8.0, "CS", 1.0)
        )
        rm.add_publication(
            Publication("p2", ["a1"], 6.0, "CS", 2.0)
        )
        # Agent a1: 8.0 * 0.5 + 6.0 * 1.0 = 10.0
        fss = rm.compute_fss("a1")
        assert fss == pytest.approx(10.0)

    def test_h_index_proxy(self):
        rm = ResearchMetrics()
        # 5 papers with scores: 10, 8, 6, 4, 2
        for i, score in enumerate([10, 8, 6, 4, 2]):
            rm.add_publication(
                Publication(f"p{i}", ["a1"], float(score), "CS", float(i))
            )
        # h-index: score >= rank for ranks 1-4, not for 5 -> h=4
        assert rm.compute_h_index_proxy("a1") == 4

    def test_summary(self):
        rm = ResearchMetrics()
        rm.add_publication(
            Publication("p1", ["a1"], 7.5, "CS", 1.0)
        )
        summary = rm.get_summary()
        assert summary["total_publications"] == 1
        assert summary["total_quality_score"] == 7.5


class TestNetworkMetrics:
    def test_add_connection(self):
        nm = NetworkMetrics()
        nm.add_connection("a1", "a2", "professional")
        assert nm.social_graph.has_edge("a1", "a2")

    def test_network_density(self):
        nm = NetworkMetrics()
        # Complete graph of 3 nodes: density = 1.0
        nm.add_connection("a1", "a2")
        nm.add_connection("a2", "a3")
        nm.add_connection("a1", "a3")
        assert nm.compute_network_density() == pytest.approx(1.0)

    def test_network_strength(self):
        nm = NetworkMetrics()
        nm.add_connection("a1", "a2")
        score = nm.compute_network_strength()
        assert 0 <= score <= 100

    def test_empty_network(self):
        nm = NetworkMetrics()
        assert nm.compute_network_density() == 0.0
        assert nm.compute_clustering_coefficient() == 0.0


class TestPrestigeMetrics:
    def test_prestige_score(self):
        pm = PrestigeMetrics()
        pm.update_rankings(10.0)
        pm.update_selectivity(1000, 100, 70)
        pm.update_endowment(1e9, 1e7)
        pm.add_faculty_award({"name": "Nobel Prize"})

        score = pm.compute_prestige_score()
        assert 0 <= score <= 100
        assert score > 50  # Should be high with these inputs

    def test_acceptance_rate(self):
        pm = PrestigeMetrics()
        pm.update_selectivity(1000, 50, 40)
        assert pm.acceptance_rate == pytest.approx(0.05)
        assert pm.yield_rate == pytest.approx(0.8)


class TestAccessibilityMetrics:
    def test_diversity_index(self):
        am = AccessibilityMetrics()
        # Perfectly diverse: 5 groups of equal size
        am.update_demographics({
            "group_a": 100,
            "group_b": 100,
            "group_c": 100,
            "group_d": 100,
            "group_e": 100,
        })
        index = am.compute_diversity_index()
        assert index == pytest.approx(0.8, abs=0.01)

    def test_affordability(self):
        am = AccessibilityMetrics()
        am.update_affordability(50000, 25000)
        score = am.compute_affordability_score()
        assert score == pytest.approx(50.0)

    def test_accessibility_score(self):
        am = AccessibilityMetrics()
        am.update_enrollment(total=1000, in_state=700, first_gen=400, pell=350)
        score = am.compute_accessibility_score()
        assert 0 <= score <= 100


class TestCoordinationMetrics:
    def test_coordination_score(self):
        cm = CoordinationMetrics()
        cm.record_collaboration(True)
        cm.record_collaboration(True)
        cm.record_collaboration(False)
        score = cm.compute_coordination_score()
        # 2/3 success = 66.67
        assert score == pytest.approx(66.67, abs=0.1)

    def test_conflict_penalty(self):
        cm = CoordinationMetrics()
        cm.record_collaboration(True)
        cm.record_conflict()
        cm.record_conflict()
        score = cm.compute_coordination_score()
        # 100 - 4 = 96
        assert score == pytest.approx(96.0)


class TestMetricsTracker:
    def test_initialization(self):
        mt = MetricsTracker("research_output")
        assert mt.success_metric == "research_output"

    def test_get_current_metrics(self):
        mt = MetricsTracker("research_output")
        metrics = mt.get_current_metrics()
        assert "research" in metrics
        assert "network" in metrics
        assert "prestige" in metrics
        assert "accessibility" in metrics
        assert "coordination" in metrics

    def test_primary_score_research(self):
        mt = MetricsTracker("research_output")
        score = mt._compute_primary_score()
        assert score == 0.0  # No data yet

    def test_primary_score_network(self):
        mt = MetricsTracker("network_quality")
        score = mt._compute_primary_score()
        assert score == 0.0  # No data yet
