"""External applicant agent that applies to the university."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class ApplicantAgent(BaseAgent):
    """External applicant seeking admission or employment.

    Applicants are injected during APPLICATION_PERIOD and interact
    with the university through the admissions/hiring process.
    """

    AVAILABLE_ACTIONS = [
        "submit_application",
        "write_essay",
        "prepare_portfolio",
        "request_recommendation",
        "attend_info_session",
        "visit_campus",
        "negotiate_offer",
        "accept_offer",
        "decline_offer",
        "wait",
    ]

    def _allowed_coordination_actions(self) -> set:
        return {"send_message", "broadcast"}

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        application_type: str = "student",
        qualifications: Dict | None = None,
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.application_type = application_type  # student, faculty, staff
        self.qualifications = qualifications or {}
        self.applications_submitted: List[Dict] = []
        self.offers_received: List[Dict] = []
        self.status: str = "prospective"  # prospective, applied, admitted, enrolled, rejected

    async def observe(self, env: Dict) -> str:
        """Observe admissions environment: deadlines, requirements, status."""
        observations = []

        if "deadlines" in env:
            for d in env["deadlines"]:
                if d.get("type") in ("application", "decision"):
                    observations.append(
                        f"Application deadline: {d['name']} on {d['date']}"
                    )

        if "notifications" in env:
            for n in env["notifications"]:
                observations.append(f"Notification: {n.get('content', '')}")
                if n.get("type") == "admission_decision":
                    self.status = n.get("decision", self.status)

        if "info_sessions" in env:
            for s in env["info_sessions"]:
                observations.append(f"Info session available: {s.get('name', '')}")

        obs_text = "; ".join(observations) if observations else "Waiting for updates."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan application activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            f"You are applying as a {self.application_type}.\n"
            f"Current status: {self.status}\n"
            f"Qualifications: {json.dumps(self.qualifications)}\n\n"
            "Based on your goals and application status, plan your next "
            "actions. Consider: deadlines, materials preparation, "
            "campus visits, and offer negotiations.\n\n"
            "Output a numbered list of 2-4 specific actions."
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
            self.current_plan = ["Prepare application materials"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority application action."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Prepare materials'}\n\n"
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
                "action": "wait",
                "parameters": {},
                "reasoning": "Default applicant action",
            }
