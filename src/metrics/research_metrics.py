"""
Research productivity metrics inspired by bibliometric standards.

Tracks publications, grants, collaborations, and derived indices
like fractional scientific strength (FSS) and h-index proxies.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List

import networkx as nx


@dataclass
class Publication:
    """A research publication produced during simulation."""

    id: str
    authors: List[str]  # Agent IDs
    quality_score: float  # 0-10, LLM-judged
    field: str
    timestamp: float  # Simulation step


class ResearchMetrics:
    """Track research output for benchmarking."""

    def __init__(self):
        self.publications: List[Publication] = []
        self.grants: Dict[str, List[Dict]] = defaultdict(list)
        self.collaborations: nx.Graph = nx.Graph()
        self.patents: List[Dict] = []
        self.startups: List[Dict] = []

    def add_publication(self, pub: Publication):
        """Record a publication and update collaboration graph."""
        self.publications.append(pub)
        for i, a1 in enumerate(pub.authors):
            for a2 in pub.authors[i + 1 :]:
                if self.collaborations.has_edge(a1, a2):
                    self.collaborations[a1][a2]["weight"] += 1
                else:
                    self.collaborations.add_edge(a1, a2, weight=1)

    def add_grant(self, agent_id: str, grant: Dict):
        """Record a grant award."""
        self.grants[agent_id].append(grant)

    def add_patent(self, patent: Dict):
        """Record a patent application."""
        self.patents.append(patent)

    def add_startup(self, startup: Dict):
        """Record a startup spinoff."""
        self.startups.append(startup)

    def compute_fss(
        self, agent_id: str, field_weights: Dict[str, float] | None = None
    ) -> float:
        """Fractional Scientific Strength per agent."""
        field_weights = field_weights or {}
        agent_pubs = [
            p for p in self.publications if agent_id in p.authors
        ]
        total = 0.0
        for pub in agent_pubs:
            fw = field_weights.get(pub.field, 1.0)
            author_fraction = 1 / len(pub.authors)
            total += pub.quality_score * fw * author_fraction
        return total

    def compute_h_index_proxy(self, agent_id: str) -> int:
        """H-index proxy based on quality scores (not real citations)."""
        pubs = [p for p in self.publications if agent_id in p.authors]
        scores = sorted([p.quality_score for p in pubs], reverse=True)
        h = 0
        for i, score in enumerate(scores, 1):
            if score >= i:
                h = i
            else:
                break
        return h

    def compute_network_centrality(self, agent_id: str) -> float:
        """Collaboration network eigenvector centrality."""
        if agent_id not in self.collaborations or len(self.collaborations) < 2:
            return 0.0
        try:
            centralities = nx.eigenvector_centrality_numpy(self.collaborations)
            return centralities.get(agent_id, 0.0)
        except nx.NetworkXError:
            return 0.0

    def get_summary(self) -> Dict:
        """Aggregate research metrics."""
        total_quality = sum(p.quality_score for p in self.publications)
        total_grants = sum(
            len(grants) for grants in self.grants.values()
        )
        return {
            "total_publications": len(self.publications),
            "total_quality_score": round(total_quality, 2),
            "avg_quality": round(
                total_quality / max(len(self.publications), 1), 2
            ),
            "total_grants": total_grants,
            "total_patents": len(self.patents),
            "total_startups": len(self.startups),
            "collaboration_edges": self.collaborations.number_of_edges(),
            "unique_collaborators": self.collaborations.number_of_nodes(),
        }
