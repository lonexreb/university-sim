"""
Campus environment managing world state, events, and spatial/temporal context.

The environment tracks:
- Academic calendar and deadlines
- Campus resources and facilities
- Ongoing events and announcements
- Inter-agent interaction opportunities
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List


@dataclass
class Deadline:
    name: str
    date: str
    type: str  # grant, paper, review, assignment, exam, thesis, report, application
    scope: str = "university"  # university, department, individual


@dataclass
class Event:
    name: str
    type: str  # conference, seminar, career_fair, social, info_session
    date: str
    scope: str = "university"


@dataclass
class Announcement:
    content: str
    scope: str  # university, department
    priority: str = "normal"  # normal, high, urgent


class CampusEnvironment:
    """Maintains the shared world state for the university simulation.

    Each simulation step, agents query the environment for their
    observable state (deadlines, events, interactions, announcements).
    """

    def __init__(self, university_config: Dict):
        self.config = university_config
        self.deadlines: List[Deadline] = []
        self.events: List[Event] = []
        self.announcements: List[Announcement] = []
        self.interactions: List[Dict[str, Any]] = []
        self.resources: Dict[str, Any] = dict(
            university_config.get("resources", {})
        )
        self.metrics_snapshot: Dict[str, float] = {}

        # Build calendar from config
        self._build_initial_calendar()

    def _build_initial_calendar(self):
        """Populate deadlines and events from university config."""
        for gd in self.config.get("events", {}).get("grant_deadlines", []):
            self.deadlines.append(
                Deadline(
                    name=gd["name"],
                    date=f"month-{gd['month']}",
                    type="grant",
                    scope="university",
                )
            )
        for conf in self.config.get("events", {}).get("conferences", []):
            self.events.append(
                Event(
                    name=conf["name"],
                    date=f"month-{conf['month']}",
                    type="conference",
                    scope="university",
                )
            )

    def update_for_phase(self, phase: str, sim_date: datetime):
        """Update environment state based on the current simulation phase."""
        self.interactions.clear()
        self.announcements.clear()

        date_str = sim_date.strftime("%Y-%m-%d")

        if phase == "semester_start":
            self.announcements.append(
                Announcement(
                    content="New semester begins. Welcome back!",
                    scope="university",
                    priority="high",
                )
            )
            self.deadlines.append(
                Deadline(
                    name="Course registration",
                    date=date_str,
                    type="assignment",
                    scope="university",
                )
            )

        elif phase == "mid_semester":
            self.deadlines.append(
                Deadline(
                    name="Midterm exams",
                    date=date_str,
                    type="exam",
                    scope="university",
                )
            )
            self.events.append(
                Event(
                    name="Research Symposium",
                    date=date_str,
                    type="seminar",
                    scope="university",
                )
            )

        elif phase == "application_period":
            self.announcements.append(
                Announcement(
                    content="Application period open for next academic year.",
                    scope="university",
                    priority="high",
                )
            )
            self.deadlines.append(
                Deadline(
                    name="Application deadline",
                    date=date_str,
                    type="application",
                    scope="university",
                )
            )
            self.events.append(
                Event(
                    name="Open House",
                    date=date_str,
                    type="info_session",
                    scope="university",
                )
            )

        elif phase == "finals":
            self.deadlines.append(
                Deadline(
                    name="Final exams",
                    date=date_str,
                    type="exam",
                    scope="university",
                )
            )
            self.deadlines.append(
                Deadline(
                    name="Final papers due",
                    date=date_str,
                    type="paper",
                    scope="university",
                )
            )

        elif phase == "summer_research":
            self.announcements.append(
                Announcement(
                    content="Summer research period. Labs open extended hours.",
                    scope="university",
                )
            )
            self.deadlines.append(
                Deadline(
                    name="Summer grant proposals",
                    date=date_str,
                    type="grant",
                    scope="university",
                )
            )

        elif phase == "hiring_season":
            self.announcements.append(
                Announcement(
                    content="Faculty hiring season. Review candidates.",
                    scope="university",
                    priority="high",
                )
            )

    def generate_random_interactions(
        self,
        agent_ids: List[str],
        phase: str,
        count: int = 5,
    ):
        """Generate plausible random inter-agent interactions."""
        if len(agent_ids) < 2:
            return

        interaction_types = {
            "semester_start": ["study_group_invite", "advising_request", "collaboration_offer"],
            "mid_semester": ["study_group_invite", "advising_request", "advisor_feedback"],
            "application_period": ["campus_tour_guide", "info_session_question"],
            "finals": ["study_group_invite", "advising_request"],
            "summer_research": ["collaboration_offer", "advising_request"],
            "hiring_season": ["collaboration_offer"],
        }

        types = interaction_types.get(phase, ["advising_request"])

        for _ in range(min(count, len(agent_ids))):
            from_agent, to_agent = random.sample(agent_ids, 2)
            itype = random.choice(types)
            self.interactions.append({
                "type": itype,
                "from": from_agent,
                "to": to_agent,
            })

    def get_state_for_agent(self, agent_id: str, agent_role: str, department: str | None = None) -> Dict:
        """Build the observable environment state for a specific agent."""
        state: Dict[str, Any] = {}

        # Deadlines relevant to the agent's role
        state["deadlines"] = [
            {"name": d.name, "date": d.date, "type": d.type}
            for d in self.deadlines
            if d.scope in ("university", department or "")
        ]

        # Events
        state["events"] = [
            {"name": e.name, "type": e.type, "date": e.date}
            for e in self.events
        ]

        # Announcements
        state["announcements"] = [
            {"content": a.content, "scope": a.scope}
            for a in self.announcements
            if a.scope in ("university", department or "")
        ]

        # Interactions involving this agent
        state["interactions"] = [
            i for i in self.interactions if i.get("to") == agent_id
        ]

        # Metrics snapshot (visible to management)
        if agent_role == "management":
            state["metrics"] = self.metrics_snapshot
            state["resources"] = self.resources

        return state
