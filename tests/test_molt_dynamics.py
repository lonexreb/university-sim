"""Tests for Molt Dynamics metrics."""

from src.metrics.molt_dynamics import MoltDynamicsMetrics


class TestMoltDynamics:
    def setup_method(self):
        self.md = MoltDynamicsMetrics()

    def test_specialization_empty(self):
        result = self.md.compute_specialization_index()
        assert result["mean_specialization"] == 0.0
        assert result["agent_count"] == 0

    def test_specialization_pure_specialist(self):
        # Agent only does one action type
        for _ in range(20):
            self.md.record_action("agent_a", "write_paper")
        result = self.md.compute_specialization_index()
        assert result["mean_specialization"] == 1.0

    def test_specialization_generalist(self):
        # Agent does many action types equally
        actions = ["write_paper", "teach", "advise", "review", "grant"]
        for action in actions:
            for _ in range(10):
                self.md.record_action("agent_a", action)
        result = self.md.compute_specialization_index()
        assert result["mean_specialization"] < 0.1  # Near zero

    def test_core_periphery_empty(self):
        result = self.md.compute_core_periphery()
        assert result["core_count"] == 0

    def test_core_periphery_unequal(self):
        # One highly active, many inactive
        for _ in range(100):
            self.md.record_action("hub", "collaborate")
        for i in range(9):
            self.md.record_action(f"peripheral_{i}", "study")

        result = self.md.compute_core_periphery()
        assert result["core_count"] == 2  # top 20% of 10
        assert result["core_activity_share"] > 0.5

    def test_communication_dynamics(self):
        self.md.record_message("a", "b")
        self.md.record_message("b", "a", response_time=1.5)
        self.md.record_message("a", "c")

        result = self.md.compute_communication_dynamics()
        assert result["total_messages"] == 3
        assert result["response_rate"] > 0
        assert result["reciprocity"] > 0  # a->b and b->a

    def test_task_coordination(self):
        self.md.record_task_event("post", creator_role="professor")
        self.md.record_task_event("complete", creator_role="professor", assignee_role="student")

        summary = self.md.get_summary()
        assert summary["task_coordination"]["tasks_posted"] == 1
        assert summary["task_coordination"]["tasks_completed"] == 1
        assert summary["task_coordination"]["cross_role_collaborations"] == 1

    def test_emergence_score_range(self):
        # Should always be 0-100
        score = self.md.compute_emergence_score()
        assert 0 <= score <= 100

        # Add some activity
        for i in range(10):
            self.md.record_action(f"a_{i}", "write_paper")
            self.md.record_message(f"a_{i}", f"a_{(i+1)%10}")
        self.md.record_task_event("post")
        self.md.record_task_event("complete", "prof", "student")

        score = self.md.compute_emergence_score()
        assert 0 <= score <= 100
        assert score > 0  # Should have some emergence

    def test_gini_coefficient(self):
        # Perfect equality
        assert MoltDynamicsMetrics._gini([10, 10, 10]) == 0.0
        # Maximum inequality
        gini = MoltDynamicsMetrics._gini([0, 0, 100])
        assert gini > 0.5
