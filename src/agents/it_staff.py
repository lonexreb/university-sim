"""IT staff agent with technology and infrastructure management behaviors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Dict, List

from .base_agent import BaseAgent, AgentIdentity

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


class ITStaffAgent(BaseAgent):
    """IT staff managing university technology infrastructure.

    Specializations include HPC systems, research computing,
    cybersecurity, and general IT support.
    """

    AVAILABLE_ACTIONS = [
        "resolve_ticket",
        "maintain_systems",
        "deploy_software",
        "manage_hpc_cluster",
        "security_audit",
        "backup_data",
        "provision_accounts",
        "upgrade_infrastructure",
        "train_users",
        "respond_to_incident",
        "continue_work",
    ]

    def __init__(
        self,
        identity: AgentIdentity,
        llm_gateway: LLMGateway,
        specialization: str = "general",
        **kwargs,
    ):
        super().__init__(identity, llm_gateway, **kwargs)
        self.specialization = specialization  # hpc_systems, research_computing, cybersecurity
        self.active_tickets: List[Dict] = []
        self.systems_managed: List[str] = []

    async def observe(self, env: Dict) -> str:
        """Observe IT environment: tickets, alerts, system status."""
        observations = []

        if "tickets" in env:
            for t in env["tickets"]:
                priority = t.get("priority", "normal")
                observations.append(
                    f"Ticket [{priority}]: {t.get('description', 'No description')}"
                )

        if "system_alerts" in env:
            for a in env["system_alerts"]:
                observations.append(
                    f"System alert: {a.get('system', 'unknown')} - {a.get('message', '')}"
                )

        if "requests" in env:
            for r in env["requests"]:
                if r.get("type") in ("software_install", "access_request", "hpc_job"):
                    observations.append(
                        f"IT request: {r['type']} from {r.get('from', 'unknown')}"
                    )

        obs_text = "; ".join(observations) if observations else "Systems running normally."
        await self.memory.add(obs_text, "observation")
        return obs_text

    async def plan(self, observation: str) -> List[str]:
        """Plan IT support and maintenance activities."""
        context = await self._build_context(observation)

        prompt = (
            f"{context}\n\n"
            f"You are an IT specialist ({self.specialization}).\n"
            "Based on current tickets, alerts, and requests, plan your "
            "next actions. Prioritize critical system issues.\n\n"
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
            self.current_plan = ["Monitor systems and process tickets"]

        return self.current_plan

    async def act(self, plan: List[str], available_actions: List[str]) -> Dict:
        """Execute highest priority IT action."""
        actions = available_actions or self._get_all_actions()
        context = await self._build_context(
            f"Plan: {plan[0] if plan else 'none'}"
        )

        actions_text = self._format_actions_for_prompt(actions)
        prompt = (
            f"{context}\n\n"
            f"AVAILABLE ACTIONS:\n{actions_text}\n\n"
            f"YOUR PLANNED ACTION:\n{plan[0] if plan else 'Monitor systems'}\n\n"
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
                "reasoning": "Default IT action",
            }
