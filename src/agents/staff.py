"""Administrative staff agent with support and coordination behaviors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class StaffAgent(BaseAgent):
    """Administrative staff supporting university operations.

    Staff types include lab managers, research coordinators, grants
    administrators, and general administrative personnel.
    """

    AVAILABLE_ACTIONS = [
        "process_paperwork",
        "coordinate_event",
        "manage_lab",
        "assist_faculty",
        "manage_grants",
        "schedule_meeting",
        "order_supplies",
        "handle_student_inquiry",
        "file_report",
        "update_records",
        "continue_work",
    ]

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        staff_type: str = "general",
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.staff_type = staff_type  # lab_manager, research_coordinator, grants_administrator
        self.workload: float = 0.5  # 0-1 scale
        self.assigned_departments: List[str] = []

    async def observe(self, env: Dict) -> str:
        """Observe operational environment: requests, deadlines, issues."""
        observations = []

        if "requests" in env:
            for r in env["requests"]:
                if r.get("type") in ("supply_order", "room_booking", "equipment"):
                    observations.append(
                        f"Request: {r['type']} from {r.get('from', 'unknown')}"
                    )

        if "deadlines" in env:
            for d in env["deadlines"]:
                if d.get("type") in ("report", "compliance", "budget"):
                    observations.append(
                        f"Administrative deadline: {d['name']} on {d['date']}"
                    )

        if "issues" in env:
            for i in env["issues"]:
                observations.append(f"Issue reported: {i.get('description', '')}")

        obs_text = "; ".join(observations) if observations else "Normal operations."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan administrative and support activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            f"You are a {self.staff_type} staff member.\n"
            "Based on your responsibilities and the current situation, "
            "plan your next actions. Prioritize urgent requests and deadlines.\n\n"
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
            self.current_plan = ["Process pending requests"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority administrative action."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Process requests'}\n\n"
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
                "reasoning": "Default staff action",
            }
