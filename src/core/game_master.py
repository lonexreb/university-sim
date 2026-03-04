"""
Concordia-style Game Master for resolving agent actions and
maintaining simulation consistency.

The Game Master:
1. Receives all agent actions for a step
2. Groups them by type for conflict resolution
3. Uses the LLM to determine outcomes with narrative
4. Tracks all outcomes in a persistent log
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway
    from .simulation_engine import SimulationState


@dataclass
class ActionOutcome:
    """Result of resolving a single agent action."""

    agent_id: str
    action: str
    success: bool
    effects: Dict[str, Any]
    narrative: str  # Natural language description of what happened


class GameMaster:
    """Resolves agent actions and maintains world state consistency.

    The GM is parameterized by the university config so that the
    same action (e.g., "submit_grant") can have different success
    probabilities depending on the institution type and resources.
    """

    def __init__(self, llm_gateway: LLMGateway, university_config: Dict):
        self.llm = llm_gateway
        self.config = university_config
        self.world_state: Dict[str, Any] = {}
        self.action_log: List[ActionOutcome] = []

        self.success_metric = university_config.get(
            "success_metric", "research_output"
        )
        self.resource_constraints = university_config.get("resources", {})

    async def resolve_actions(
        self,
        actions: Dict[str, Dict],  # agent_id -> action dict
        sim_state: SimulationState,
    ) -> List[ActionOutcome]:
        """Resolve all agent actions for this simulation step."""
        outcomes: List[ActionOutcome] = []

        # Group actions by type for batch resolution
        action_groups: Dict[str, List[tuple]] = {}
        for agent_id, action in actions.items():
            action_type = action.get("action", "none")
            if action_type not in action_groups:
                action_groups[action_type] = []
            action_groups[action_type].append((agent_id, action))

        # Resolve each group (parallelizable in the future)
        for action_type, group in action_groups.items():
            group_outcomes = await self._resolve_action_group(
                action_type, group, sim_state
            )
            outcomes.extend(group_outcomes)

        self.action_log.extend(outcomes)
        return outcomes

    async def _resolve_action_group(
        self,
        action_type: str,
        actions: List[tuple],
        sim_state: SimulationState,
    ) -> List[ActionOutcome]:
        """Resolve a group of same-type actions, handling conflicts."""
        actions_desc = "\n".join(
            f"Agent {aid}: {json.dumps(a)}" for aid, a in actions
        )

        prompt = (
            "You are the Game Master for a university simulation.\n\n"
            f"SIMULATION STATE:\n"
            f"- Date: {sim_state.sim_date}\n"
            f"- Phase: {sim_state.phase.value}\n"
            f"- University type: {self.config.get('type', 'generic')}\n"
            f"- Success metric: {self.success_metric}\n\n"
            f"ACTIONS TO RESOLVE:\n{actions_desc}\n\n"
            "For each action, determine:\n"
            "1. Whether it succeeds (considering resources, conflicts, realism)\n"
            "2. What effects it has on the world state\n"
            "3. A brief narrative description\n\n"
            "Respond in JSON array format:\n"
            '[{"agent_id": "...", "success": true, "effects": {}, '
            '"narrative": "..."}]'
        )

        response = await self.llm.chat_async(
            [
                {
                    "role": "system",
                    "content": "You are a fair and realistic simulation Game Master. Always respond with valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=1024,
        )

        try:
            # Try to parse the full JSON array
            content = response["content"].strip()
            # Handle potential markdown code blocks
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            results = json.loads(content)
            return [
                ActionOutcome(
                    agent_id=r["agent_id"],
                    action=action_type,
                    success=r.get("success", True),
                    effects=r.get("effects", {}),
                    narrative=r.get("narrative", "Action completed."),
                )
                for r in results
            ]
        except (json.JSONDecodeError, KeyError, TypeError):
            # Fallback: all actions succeed with minimal effects
            return [
                ActionOutcome(
                    agent_id=aid,
                    action=action_type,
                    success=True,
                    effects={},
                    narrative="Action completed.",
                )
                for aid, _ in actions
            ]

    def get_action_log(self) -> List[Dict]:
        """Return action log as serializable dicts."""
        return [
            {
                "agent_id": o.agent_id,
                "action": o.action,
                "success": o.success,
                "effects": o.effects,
                "narrative": o.narrative,
            }
            for o in self.action_log
        ]
