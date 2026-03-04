"""
Network quality metrics for measuring collaboration and social dynamics.

Used primarily by business school simulations where network_quality
is the success metric.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

import networkx as nx


class NetworkMetrics:
    """Track social and professional network metrics."""

    def __init__(self):
        self.social_graph: nx.Graph = nx.Graph()
        self.alumni_connections: List[Dict] = []
        self.corporate_partnerships: List[Dict] = []
        self.mentorship_edges: List[tuple] = []

    def add_connection(
        self,
        agent_a: str,
        agent_b: str,
        connection_type: str = "professional",
        weight: float = 1.0,
    ):
        """Record a social/professional connection."""
        if self.social_graph.has_edge(agent_a, agent_b):
            self.social_graph[agent_a][agent_b]["weight"] += weight
        else:
            self.social_graph.add_edge(
                agent_a, agent_b, type=connection_type, weight=weight
            )

    def add_alumni_connection(self, connection: Dict):
        """Record an alumni network connection."""
        self.alumni_connections.append(connection)

    def add_partnership(self, partnership: Dict):
        """Record a corporate partnership."""
        self.corporate_partnerships.append(partnership)

    def compute_network_density(self) -> float:
        """Overall network density (0-1)."""
        if len(self.social_graph) < 2:
            return 0.0
        return nx.density(self.social_graph)

    def compute_clustering_coefficient(self) -> float:
        """Average clustering coefficient across the network."""
        if len(self.social_graph) < 3:
            return 0.0
        return nx.average_clustering(self.social_graph)

    def compute_agent_centrality(self, agent_id: str) -> float:
        """Betweenness centrality for an agent."""
        if agent_id not in self.social_graph or len(self.social_graph) < 2:
            return 0.0
        centralities = nx.betweenness_centrality(self.social_graph)
        return centralities.get(agent_id, 0.0)

    def compute_network_strength(self) -> float:
        """Composite network strength score (0-100)."""
        density = self.compute_network_density()
        clustering = self.compute_clustering_coefficient()
        alumni_score = min(len(self.alumni_connections) / 100, 1.0)
        partnership_score = min(len(self.corporate_partnerships) / 50, 1.0)

        return round(
            (density * 25 + clustering * 25 + alumni_score * 25 + partnership_score * 25),
            2,
        )

    def get_summary(self) -> Dict:
        """Aggregate network metrics."""
        return {
            "total_connections": self.social_graph.number_of_edges(),
            "network_density": round(self.compute_network_density(), 4),
            "clustering_coefficient": round(
                self.compute_clustering_coefficient(), 4
            ),
            "network_strength": self.compute_network_strength(),
            "alumni_connections": len(self.alumni_connections),
            "corporate_partnerships": len(self.corporate_partnerships),
        }
