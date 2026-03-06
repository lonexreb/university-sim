"""
Shared task board for emergent agent coordination.

Inspired by OpenClaw Agent Teams RFC — agents post, claim, and complete
shared tasks with dependency tracking. This enables bottom-up coordination
alongside the Game Master's top-down resolution.

Tasks flow: OPEN -> CLAIMED -> IN_PROGRESS -> COMPLETED/FAILED
Dependencies block tasks from being claimed until prerequisites are met.
"""

from __future__ import annotations

import uuid
import time
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class TaskStatus(Enum):
    OPEN = "open"
    CLAIMED = "claimed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"  # Has unmet dependencies


class TaskPriority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


@dataclass
class SharedTask:
    """A task on the shared board that agents can claim and work on."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    creator_id: str = ""
    assignee_id: Optional[str] = None
    status: TaskStatus = TaskStatus.OPEN
    priority: TaskPriority = TaskPriority.MEDIUM

    # Scoping
    required_role: Optional[str] = None       # Only agents with this role can claim
    department: Optional[str] = None           # Scoped to department

    # Dependencies: task IDs that must be COMPLETED before this can be claimed
    depends_on: List[str] = field(default_factory=list)

    # Outcome
    result: Optional[str] = None
    effects: Dict[str, Any] = field(default_factory=dict)

    # Timestamps
    created_at: float = field(default_factory=time.time)
    claimed_at: Optional[float] = None
    completed_at: Optional[float] = None

    # Metadata for tracking
    tags: List[str] = field(default_factory=list)
    step_created: int = 0


class TaskBoard:
    """Shared task board enabling agent self-coordination.

    Agents can:
    - post_task(): Create a new task for others to pick up
    - claim_task(): Take ownership of an open task
    - update_task(): Move task through status transitions
    - get_available_tasks(): See tasks they can work on (filtered by role/deps)
    - complete_task(): Mark a task done with results

    The board tracks task flow metrics for measuring coordination quality.
    """

    def __init__(self):
        self._tasks: Dict[str, SharedTask] = {}
        self._history: List[Dict[str, Any]] = []  # Audit trail

    def post_task(
        self,
        creator_id: str,
        title: str,
        description: str = "",
        priority: TaskPriority = TaskPriority.MEDIUM,
        required_role: Optional[str] = None,
        department: Optional[str] = None,
        depends_on: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        step: int = 0,
    ) -> SharedTask:
        """Post a new task to the board."""
        task = SharedTask(
            title=title,
            description=description,
            creator_id=creator_id,
            priority=priority,
            required_role=required_role,
            department=department,
            depends_on=depends_on or [],
            tags=tags or [],
            step_created=step,
        )

        # Check if blocked by unmet dependencies
        if task.depends_on:
            unmet = [
                dep_id for dep_id in task.depends_on
                if dep_id not in self._tasks
                or self._tasks[dep_id].status != TaskStatus.COMPLETED
            ]
            if unmet:
                task.status = TaskStatus.BLOCKED

        self._tasks[task.id] = task
        self._log("post", task.id, creator_id, step=step)
        return task

    def claim_task(self, task_id: str, agent_id: str) -> bool:
        """Claim an open task. Returns False if not available."""
        task = self._tasks.get(task_id)
        if not task or task.status not in (TaskStatus.OPEN,):
            return False

        task.assignee_id = agent_id
        task.status = TaskStatus.CLAIMED
        task.claimed_at = time.time()
        self._log("claim", task_id, agent_id)
        return True

    def start_task(self, task_id: str, agent_id: str) -> bool:
        """Move a claimed task to in-progress."""
        task = self._tasks.get(task_id)
        if not task or task.status != TaskStatus.CLAIMED or task.assignee_id != agent_id:
            return False

        task.status = TaskStatus.IN_PROGRESS
        self._log("start", task_id, agent_id)
        return True

    def complete_task(
        self,
        task_id: str,
        agent_id: str,
        result: Optional[str] = None,
        effects: Optional[Dict] = None,
    ) -> bool:
        """Complete a task with optional results."""
        task = self._tasks.get(task_id)
        if not task or task.assignee_id != agent_id:
            return False
        if task.status not in (TaskStatus.CLAIMED, TaskStatus.IN_PROGRESS):
            return False

        task.status = TaskStatus.COMPLETED
        task.completed_at = time.time()
        task.result = result
        if effects:
            task.effects.update(effects)

        self._log("complete", task_id, agent_id)

        # Unblock dependent tasks
        self._check_unblock_dependents(task_id)
        return True

    def fail_task(self, task_id: str, agent_id: str, reason: str = "") -> bool:
        """Mark a task as failed."""
        task = self._tasks.get(task_id)
        if not task or task.assignee_id != agent_id:
            return False

        task.status = TaskStatus.FAILED
        task.result = reason
        self._log("fail", task_id, agent_id)
        return True

    def get_available_tasks(
        self,
        agent_role: Optional[str] = None,
        department: Optional[str] = None,
    ) -> List[SharedTask]:
        """Get tasks an agent can claim, filtered by role and department."""
        available = []
        for task in self._tasks.values():
            if task.status != TaskStatus.OPEN:
                continue
            if task.required_role and task.required_role != agent_role:
                continue
            if task.department and task.department != department:
                continue
            available.append(task)

        # Sort by priority (highest first), then creation time
        available.sort(
            key=lambda t: (-t.priority.value, t.created_at)
        )
        return available

    def get_agent_tasks(self, agent_id: str) -> List[SharedTask]:
        """Get all tasks assigned to an agent."""
        return [
            t for t in self._tasks.values()
            if t.assignee_id == agent_id
        ]

    def get_task(self, task_id: str) -> Optional[SharedTask]:
        """Get a specific task by ID."""
        return self._tasks.get(task_id)

    def _check_unblock_dependents(self, completed_task_id: str):
        """Unblock tasks whose dependencies are now met."""
        for task in self._tasks.values():
            if task.status != TaskStatus.BLOCKED:
                continue
            if completed_task_id not in task.depends_on:
                continue
            # Check if ALL dependencies are now completed
            all_met = all(
                self._tasks.get(dep_id) and self._tasks[dep_id].status == TaskStatus.COMPLETED
                for dep_id in task.depends_on
            )
            if all_met:
                task.status = TaskStatus.OPEN

    def _log(self, action: str, task_id: str, agent_id: str, **kwargs):
        """Record action in audit trail."""
        self._history.append({
            "action": action,
            "task_id": task_id,
            "agent_id": agent_id,
            "timestamp": time.time(),
            **kwargs,
        })

    def get_stats(self) -> Dict[str, Any]:
        """Task board statistics for metrics."""
        by_status = defaultdict(int)
        for task in self._tasks.values():
            by_status[task.status.value] += 1

        completed = [t for t in self._tasks.values() if t.status == TaskStatus.COMPLETED]
        avg_completion_time = 0.0
        if completed:
            times = [
                (t.completed_at - t.created_at)
                for t in completed
                if t.completed_at
            ]
            avg_completion_time = sum(times) / len(times) if times else 0.0

        creators = set(t.creator_id for t in self._tasks.values())
        assignees = set(t.assignee_id for t in self._tasks.values() if t.assignee_id)

        return {
            "total_tasks": len(self._tasks),
            "by_status": dict(by_status),
            "avg_completion_time": round(avg_completion_time, 2),
            "unique_creators": len(creators),
            "unique_assignees": len(assignees),
            "completion_rate": (
                len(completed) / max(len(self._tasks), 1)
            ),
            "total_events": len(self._history),
        }
