"""
Molt Dynamics metrics inspired by Moltbook research (arxiv 2603.03555).

Measures emergent multi-agent coordination phenomena:
- Role specialization: do agents naturally differentiate beyond assigned roles?
- Core-periphery structure: are some agents coordination hubs?
- Communication dynamics: response rates, threading, information flow
- Emergence score: composite measure of bottom-up coordination
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx


class MoltDynamicsMetrics:
    """Track emergent coordination dynamics across the agent population.

    Inspired by the Molt Dynamics paper which observed 90K+ active agents
    on Moltbook and found that without coordination protocols, 93% of
    agents remain peripheral. Our Game Master + Task Board + Messaging
    should produce richer dynamics.
    """

    def __init__(self):
        # Action distributions per agent (for specialization detection)
        self._agent_actions: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

        # Communication graph (directed, weighted by message count)
        self._comm_graph: nx.DiGraph = nx.DiGraph()

        # Message tracking
        self._messages_sent: int = 0
        self._messages_responded: int = 0  # Messages that got a reply
        self._response_times: List[float] = []

        # Task board tracking
        self._tasks_posted: int = 0
        self._tasks_completed: int = 0
        self._cross_role_collaborations: int = 0

        # Per-step activity counts
        self._agent_activity: Dict[str, int] = defaultdict(int)  # total actions per agent

    def record_action(self, agent_id: str, action: str):
        """Record an agent's action for specialization analysis."""
        self._agent_actions[agent_id][action] += 1
        self._agent_activity[agent_id] += 1

    def record_message(self, sender_id: str, recipient_id: str, response_time: Optional[float] = None):
        """Record a direct message between agents."""
        self._messages_sent += 1
        if self._comm_graph.has_edge(sender_id, recipient_id):
            self._comm_graph[sender_id][recipient_id]["weight"] += 1
        else:
            self._comm_graph.add_edge(sender_id, recipient_id, weight=1)

        if response_time is not None:
            self._messages_responded += 1
            self._response_times.append(response_time)

    def record_task_event(self, event_type: str, creator_role: str = "", assignee_role: str = ""):
        """Record task board activity."""
        if event_type == "post":
            self._tasks_posted += 1
        elif event_type == "complete":
            self._tasks_completed += 1
            if creator_role and assignee_role and creator_role != assignee_role:
                self._cross_role_collaborations += 1

    # --- Role Specialization ---

    def compute_specialization_index(self) -> Dict[str, Any]:
        """Measure how specialized agents are in their action choices.

        Uses Shannon entropy of each agent's action distribution.
        Low entropy = highly specialized, high entropy = generalist.
        Returns per-agent and population-level specialization stats.
        """
        if not self._agent_actions:
            return {"mean_specialization": 0.0, "agent_count": 0, "clusters": 0}

        specializations: Dict[str, float] = {}
        max_entropy = 0.0

        # Compute all unique actions across population
        all_actions: Set[str] = set()
        for actions in self._agent_actions.values():
            all_actions.update(actions.keys())

        if all_actions:
            max_entropy = math.log2(len(all_actions)) if len(all_actions) > 1 else 1.0

        for agent_id, actions in self._agent_actions.items():
            total = sum(actions.values())
            if total == 0:
                specializations[agent_id] = 0.0
                continue

            entropy = 0.0
            for count in actions.values():
                p = count / total
                if p > 0:
                    entropy -= p * math.log2(p)

            # Specialization = 1 - normalized_entropy (1 = pure specialist, 0 = uniform)
            specializations[agent_id] = 1.0 - (entropy / max_entropy) if max_entropy > 0 else 0.0

        values = list(specializations.values())
        mean_spec = sum(values) / len(values) if values else 0.0

        # Simple clustering: group agents by their dominant action
        dominant_actions: Dict[str, List[str]] = defaultdict(list)
        for agent_id, actions in self._agent_actions.items():
            if actions:
                dominant = max(actions, key=actions.get)
                dominant_actions[dominant].append(agent_id)

        return {
            "mean_specialization": round(mean_spec, 4),
            "agent_count": len(specializations),
            "clusters": len(dominant_actions),
            "cluster_sizes": {k: len(v) for k, v in dominant_actions.items()},
            "top_specialists": sorted(
                specializations.items(), key=lambda x: x[1], reverse=True
            )[:5],
        }

    # --- Core-Periphery Structure ---

    def compute_core_periphery(self, activity_threshold_pct: float = 0.2) -> Dict[str, Any]:
        """Identify core (highly active) vs peripheral agents.

        Core agents are those in the top `activity_threshold_pct` of activity.
        Inspired by Moltbook finding that 93.5% of agents were peripheral.
        """
        if not self._agent_activity:
            return {"core_count": 0, "periphery_count": 0, "core_pct": 0.0}

        sorted_agents = sorted(
            self._agent_activity.items(), key=lambda x: x[1], reverse=True
        )
        n = len(sorted_agents)
        core_cutoff = max(1, int(n * activity_threshold_pct))

        core_agents = [aid for aid, _ in sorted_agents[:core_cutoff]]
        periphery_agents = [aid for aid, _ in sorted_agents[core_cutoff:]]

        # Core agents' share of total activity
        total_activity = sum(self._agent_activity.values())
        core_activity = sum(self._agent_activity[a] for a in core_agents)

        # Communication density within core vs overall
        core_set = set(core_agents)
        core_edges = sum(
            1 for u, v in self._comm_graph.edges()
            if u in core_set and v in core_set
        )
        total_edges = self._comm_graph.number_of_edges()

        return {
            "core_count": len(core_agents),
            "periphery_count": len(periphery_agents),
            "core_pct": round(len(core_agents) / max(n, 1), 4),
            "core_activity_share": round(core_activity / max(total_activity, 1), 4),
            "core_comm_density": round(core_edges / max(total_edges, 1), 4),
            "gini_coefficient": self._gini(list(self._agent_activity.values())),
        }

    # --- Communication Dynamics ---

    def compute_communication_dynamics(self) -> Dict[str, Any]:
        """Analyze communication patterns across the agent population."""
        response_rate = (
            self._messages_responded / max(self._messages_sent, 1)
        )
        avg_response_time = (
            sum(self._response_times) / len(self._response_times)
            if self._response_times else 0.0
        )

        # Network metrics on communication graph
        reciprocity = 0.0
        if self._comm_graph.number_of_edges() > 0:
            reciprocal = sum(
                1 for u, v in self._comm_graph.edges()
                if self._comm_graph.has_edge(v, u)
            )
            reciprocity = reciprocal / self._comm_graph.number_of_edges()

        # Information flow: who are the bridges?
        bridges: List[str] = []
        if len(self._comm_graph) > 2:
            try:
                centrality = nx.betweenness_centrality(self._comm_graph)
                bridges = sorted(centrality, key=centrality.get, reverse=True)[:5]
            except Exception:
                pass

        return {
            "total_messages": self._messages_sent,
            "response_rate": round(response_rate, 4),
            "avg_response_time": round(avg_response_time, 4),
            "reciprocity": round(reciprocity, 4),
            "information_bridges": bridges,
            "comm_graph_density": (
                nx.density(self._comm_graph) if len(self._comm_graph) > 1 else 0.0
            ),
        }

    # --- Composite Emergence Score ---

    def compute_emergence_score(self) -> float:
        """Composite score (0-100) measuring emergent coordination quality.

        Combines:
        - Specialization diversity (do agents differentiate?)
        - Communication reciprocity (do they respond to each other?)
        - Task completion rate (do shared tasks get done?)
        - Cross-role collaboration (do different roles work together?)
        - Core-periphery balance (is activity distributed, not concentrated?)
        """
        spec = self.compute_specialization_index()
        comm = self.compute_communication_dynamics()
        cp = self.compute_core_periphery()

        # 1. Specialization: higher mean spec = more differentiation (weight 20)
        spec_score = min(spec["mean_specialization"] * 100, 100) * 0.20

        # 2. Communication reciprocity (weight 20)
        comm_score = comm["reciprocity"] * 100 * 0.20

        # 3. Task completion rate (weight 20)
        task_rate = self._tasks_completed / max(self._tasks_posted, 1)
        task_score = min(task_rate * 100, 100) * 0.20

        # 4. Cross-role collaboration (weight 20)
        cross_rate = self._cross_role_collaborations / max(self._tasks_completed, 1)
        cross_score = min(cross_rate * 100, 100) * 0.20

        # 5. Activity distribution — prefer lower Gini (more equal) (weight 20)
        gini = cp.get("gini_coefficient", 0.5)
        dist_score = (1.0 - gini) * 100 * 0.20

        return round(spec_score + comm_score + task_score + cross_score + dist_score, 2)

    # --- Summary ---

    def get_summary(self) -> Dict[str, Any]:
        """Full Molt Dynamics summary."""
        return {
            "emergence_score": self.compute_emergence_score(),
            "specialization": self.compute_specialization_index(),
            "core_periphery": self.compute_core_periphery(),
            "communication": self.compute_communication_dynamics(),
            "task_coordination": {
                "tasks_posted": self._tasks_posted,
                "tasks_completed": self._tasks_completed,
                "completion_rate": round(
                    self._tasks_completed / max(self._tasks_posted, 1), 4
                ),
                "cross_role_collaborations": self._cross_role_collaborations,
            },
        }

    # --- Utilities ---

    @staticmethod
    def _gini(values: List[int]) -> float:
        """Compute Gini coefficient (0 = perfect equality, 1 = max inequality)."""
        if not values or all(v == 0 for v in values):
            return 0.0
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        cumulative = sum((2 * i - n + 1) * v for i, v in enumerate(sorted_vals))
        return round(cumulative / (n * sum(sorted_vals)), 4)
