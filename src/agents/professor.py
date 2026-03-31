"""Professor agent with research, teaching, and mentorship behaviors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class ProfessorAgent(BaseAgent):
    """Professor with research output, teaching, and advisory duties.

    Professors optimize for their university's success metric while
    balancing personal career goals (publications, grants, tenure).
    """

    AVAILABLE_ACTIONS = [
        "write_paper",
        "submit_grant",
        "teach_class",
        "advise_student",
        "review_paper",
        "attend_conference",
        "collaborate",
        "serve_on_committee",
        "recruit_student",
        "file_patent",
        "continue_work",
    ]

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        research_focus: List[str] | None = None,
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.research_focus: List[str] = research_focus or []
        self.publications: List[Dict] = []
        self.grants: List[Dict] = []
        self.advisees: List[str] = []  # Student agent IDs
        self.courses: List[str] = []

    async def observe(self, env: Dict) -> str:
        """Observe academic environment: deadlines, interactions, announcements."""
        observations = []

        if "deadlines" in env:
            for d in env["deadlines"]:
                if d.get("type") in ("grant", "paper", "review"):
                    observations.append(
                        f"Deadline approaching: {d['name']} on {d['date']}"
                    )

        if "interactions" in env:
            for i in env["interactions"]:
                if i.get("type") == "advising_request":
                    observations.append(
                        f"Student {i['from']} requested advising meeting"
                    )
                elif i.get("type") == "collaboration_offer":
                    observations.append(
                        f"Received collaboration offer from {i['from']}"
                    )

        if "announcements" in env:
            for a in env["announcements"]:
                scope = a.get("scope", "")
                if scope in (self.identity.department, "university"):
                    observations.append(f"Announcement: {a['content']}")

        obs_text = "; ".join(observations) if observations else "Routine day."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan research, teaching, and service activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            "Based on your goals and the current situation, create a plan "
            "for your next actions. Consider: research progress, student "
            "advising, course preparation, grant applications, collaborations.\n\n"
            "Output a numbered list of 3-5 specific actions you will take."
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
            self.current_plan = ["Continue current research work"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority action from plan."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Continue current work'}\n\n"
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
                "action": "continue_work",
                "parameters": {},
                "reasoning": "Default action",
            }
