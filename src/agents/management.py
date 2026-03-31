"""University management agent with strategic and administrative behaviors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class ManagementAgent(BaseAgent):
    """University management making strategic institutional decisions.

    Roles include department heads, deans, and research directors.
    Management agents optimize for the university's declared success
    metric while balancing stakeholder interests.
    """

    AVAILABLE_ACTIONS = [
        "allocate_budget",
        "hire_faculty",
        "approve_program",
        "set_policy",
        "fundraise",
        "evaluate_performance",
        "strategic_planning",
        "handle_crisis",
        "approve_grant",
        "negotiate_partnership",
        "review_admissions",
        "review_application",
        "continue_work",
    ]

    def _allowed_coordination_actions(self) -> set:
        return {"send_message", "broadcast", "post_task"}

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        management_role: str = "department_head",
        budget_authority: float = 0.0,
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.management_role = management_role  # department_head, dean, research_director
        self.budget_authority = budget_authority
        self.direct_reports: List[str] = []  # Agent IDs
        self.active_initiatives: List[Dict] = []

    async def observe(self, env: Dict) -> str:
        """Observe institutional environment: metrics, reports, requests."""
        observations = []

        if "metrics" in env:
            for name, value in env["metrics"].items():
                observations.append(f"Metric update: {name} = {value}")

        if "requests" in env:
            for r in env["requests"]:
                if r.get("type") in ("budget", "hiring", "policy"):
                    observations.append(
                        f"Management request: {r['type']} from {r.get('from', 'unknown')}"
                    )

        if "reports" in env:
            for r in env["reports"]:
                observations.append(f"Report: {r.get('summary', '')}")

        if "crises" in env:
            for c in env["crises"]:
                observations.append(
                    f"URGENT: {c.get('description', 'Crisis reported')}"
                )

        obs_text = "; ".join(observations) if observations else "Institution operating normally."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan strategic and administrative activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            f"You are a {self.management_role} with budget authority "
            f"of ${self.budget_authority:,.0f}.\n"
            "Based on institutional goals and the current situation, "
            "plan your next actions. Consider: strategic priorities, "
            "resource allocation, personnel, and stakeholder needs.\n\n"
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
            self.current_plan = ["Review institutional performance metrics"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority management action."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Review metrics'}\n\n"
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
                "reasoning": "Default management action",
            }
