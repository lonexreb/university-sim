"""Student agent with academic, social, and career behaviors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class StudentAgent(BaseAgent):
    """Student navigating coursework, research, and career planning.

    Students vary by level (undergraduate, masters, PhD) and optimize
    for grades, skill development, networking, and career placement.
    """

    AVAILABLE_ACTIONS = [
        "attend_class",
        "study",
        "do_research",
        "meet_advisor",
        "network",
        "apply_for_internship",
        "join_club",
        "collaborate_on_project",
        "submit_assignment",
        "attend_seminar",
        "apply_for_grant",
        "write_thesis",
        "socialize",
        "continue_work",
    ]

    def _allowed_coordination_actions(self) -> set:
        return {"send_message", "broadcast", "claim_task", "complete_task"}

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        level: str = "undergraduate",
        gpa: float = 3.0,
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.level = level  # undergraduate, masters, phd
        self.gpa: float = gpa
        self.courses_enrolled: List[str] = []
        self.advisor_id: str | None = None
        self.skills: List[str] = []
        self.extracurriculars: List[str] = []

    async def observe(self, env: Dict) -> str:
        """Observe campus environment: classes, deadlines, social events."""
        observations = []

        if "deadlines" in env:
            for d in env["deadlines"]:
                if d.get("type") in ("assignment", "exam", "thesis"):
                    observations.append(
                        f"Deadline: {d['name']} due {d['date']}"
                    )

        if "interactions" in env:
            for i in env["interactions"]:
                if i.get("type") == "study_group_invite":
                    observations.append(
                        f"Study group invite from {i['from']}"
                    )
                elif i.get("type") == "advisor_feedback":
                    observations.append(
                        f"Received feedback from advisor: {i.get('content', '')}"
                    )

        if "events" in env:
            for e in env["events"]:
                if e.get("type") in ("career_fair", "seminar", "social"):
                    observations.append(f"Event: {e['name']}")

        obs_text = "; ".join(observations) if observations else "Quiet day on campus."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan academic, research, and social activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            f"You are a {self.level} student with GPA {self.gpa:.1f}.\n"
            "Based on your goals and situation, plan your next actions. "
            "Consider: coursework, research, networking, career prep, "
            "extracurriculars.\n\n"
            "Output a numbered list of 3-5 specific actions."
        )

        response = await self.llm.chat_async(
            [{"role": "user", "content": prompt}],
            max_tokens=512,
        )

        self.current_plan = [
            line.strip().lstrip("0123456789.)-").strip()
            for line in response["content"].split("\n")
            if line.strip() and line.strip()[0].isdigit()
        ]

        if not self.current_plan:
            self.current_plan = ["Attend classes and study"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority action."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Study'}\n\n"
            "Select the best matching action and provide parameters. "
            'Respond in JSON:\n'
            '{"action": "<action_name>", "parameters": {...}, '
            '"reasoning": "<brief explanation>"}'
        )

        response = await self.llm.chat_async(
            [{"role": "user", "content": prompt}],
            max_tokens=256,
        )

        try:
            return json.loads(response["content"])
        except (json.JSONDecodeError, KeyError):
            return {
                "action": "study",
                "parameters": {},
                "reasoning": "Default student action",
            }
