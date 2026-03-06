"""Tests for the shared task board system."""

from src.core.task_board import TaskBoard, TaskPriority, TaskStatus


class TestTaskBoard:
    def setup_method(self):
        self.board = TaskBoard()

    def test_post_and_get(self):
        task = self.board.post_task(
            creator_id="prof_1",
            title="Review paper draft",
            priority=TaskPriority.HIGH,
        )
        assert task.status == TaskStatus.OPEN
        assert self.board.get_task(task.id) is task

    def test_claim_and_complete(self):
        task = self.board.post_task("prof_1", "Grade assignments")
        assert self.board.claim_task(task.id, "staff_1")
        assert task.status == TaskStatus.CLAIMED
        assert task.assignee_id == "staff_1"

        assert self.board.complete_task(task.id, "staff_1", result="All graded")
        assert task.status == TaskStatus.COMPLETED
        assert task.result == "All graded"

    def test_cannot_claim_non_open(self):
        task = self.board.post_task("prof_1", "Task A")
        self.board.claim_task(task.id, "stu_1")
        assert not self.board.claim_task(task.id, "stu_2")

    def test_cannot_complete_others_task(self):
        task = self.board.post_task("prof_1", "Task A")
        self.board.claim_task(task.id, "stu_1")
        assert not self.board.complete_task(task.id, "stu_2")

    def test_dependency_blocking(self):
        t1 = self.board.post_task("prof_1", "Write paper")
        t2 = self.board.post_task(
            "prof_1", "Submit paper",
            depends_on=[t1.id],
        )
        assert t2.status == TaskStatus.BLOCKED

        # Cannot claim blocked task
        assert not self.board.claim_task(t2.id, "stu_1")

        # Complete dependency → unblock
        self.board.claim_task(t1.id, "prof_1")
        self.board.complete_task(t1.id, "prof_1")
        assert t2.status == TaskStatus.OPEN

    def test_multi_dependency(self):
        t1 = self.board.post_task("a", "Gather data")
        t2 = self.board.post_task("a", "Run analysis")
        t3 = self.board.post_task("a", "Write report", depends_on=[t1.id, t2.id])
        assert t3.status == TaskStatus.BLOCKED

        self.board.claim_task(t1.id, "b")
        self.board.complete_task(t1.id, "b")
        assert t3.status == TaskStatus.BLOCKED  # t2 still incomplete

        self.board.claim_task(t2.id, "c")
        self.board.complete_task(t2.id, "c")
        assert t3.status == TaskStatus.OPEN

    def test_role_filtering(self):
        self.board.post_task("mgmt_1", "Budget review", required_role="management")
        self.board.post_task("mgmt_1", "General task")

        prof_tasks = self.board.get_available_tasks(agent_role="professor")
        assert len(prof_tasks) == 1
        assert prof_tasks[0].title == "General task"

        mgmt_tasks = self.board.get_available_tasks(agent_role="management")
        assert len(mgmt_tasks) == 2

    def test_priority_sorting(self):
        self.board.post_task("a", "Low", priority=TaskPriority.LOW)
        self.board.post_task("a", "Urgent", priority=TaskPriority.URGENT)
        self.board.post_task("a", "Medium", priority=TaskPriority.MEDIUM)

        tasks = self.board.get_available_tasks()
        assert tasks[0].title == "Urgent"
        assert tasks[-1].title == "Low"

    def test_fail_task(self):
        task = self.board.post_task("a", "Risky task")
        self.board.claim_task(task.id, "b")
        assert self.board.fail_task(task.id, "b", "Out of resources")
        assert task.status == TaskStatus.FAILED
        assert task.result == "Out of resources"

    def test_stats(self):
        t1 = self.board.post_task("a", "T1")
        t2 = self.board.post_task("b", "T2")
        self.board.claim_task(t1.id, "c")
        self.board.complete_task(t1.id, "c")

        stats = self.board.get_stats()
        assert stats["total_tasks"] == 2
        assert stats["by_status"]["completed"] == 1
        assert stats["by_status"]["open"] == 1
        assert stats["unique_creators"] == 2
        assert stats["completion_rate"] == 0.5
