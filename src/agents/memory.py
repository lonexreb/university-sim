"""
Generative Agents-style memory system with stream, retrieval, and reflection.

Based on: "Generative Agents: Interactive Simulacra of Human Behavior"
(Park et al., 2023). Uses importance scoring, recency decay, and
relevance-based retrieval to produce believable agent behavior.
"""

from __future__ import annotations

import uuid
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Optional

if TYPE_CHECKING:
    from src.llm.gateway import LLMGateway


@dataclass
class Memory:
    """Single memory entry in the memory stream."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    content: str = ""
    importance: float = 5.0  # 1-10 scale, LLM-rated
    memory_type: str = "observation"  # observation, reflection, plan
    embedding: Optional[List[float]] = None


class MemorySystem:
    """Three-tier memory: stream -> retrieval -> reflection.

    Retrieval scoring combines:
      - Recency (exponential decay)
      - Importance (LLM-rated 1-10)
      - Relevance (cosine similarity of embeddings)
    """

    def __init__(
        self,
        llm_gateway: LLMGateway,
        reflection_threshold: int = 100,
        embedding_model: str = "text-embedding-3-small",
    ):
        self.stream: List[Memory] = []
        self.llm = llm_gateway
        self.reflection_threshold = reflection_threshold
        self._reflecting = False  # Guard against recursive reflection
        self._embedding_model = embedding_model
        self._embedding_cache: Dict[str, List[float]] = {}
        self._use_real_embeddings: Optional[bool] = None  # Lazy detection

    async def add(
        self,
        content: str,
        memory_type: str = "observation",
    ) -> Memory:
        """Add memory with LLM-based importance scoring."""
        importance = await self._rate_importance(content)

        memory = Memory(
            content=content,
            importance=importance,
            memory_type=memory_type,
            timestamp=datetime.now(),
        )

        memory.embedding = await self._embed(content)
        self.stream.append(memory)

        # Trigger reflection when non-reflection memories accumulate
        if not self._reflecting:
            non_reflections = [
                m for m in self.stream if m.memory_type != "reflection"
            ]
            if (
                len(non_reflections) > 0
                and len(non_reflections) % self.reflection_threshold == 0
            ):
                await self._reflect()

        return memory

    def add_sync(self, content: str, memory_type: str = "observation") -> Memory:
        """Synchronous add for initialization (no LLM calls)."""
        memory = Memory(
            content=content,
            importance=5.0,
            memory_type=memory_type,
            timestamp=datetime.now(),
        )
        self.stream.append(memory)
        return memory

    async def retrieve(self, query: str, k: int = 10) -> List[Memory]:
        """Retrieve top-k relevant memories using composite scoring."""
        query_embedding = await self._embed(query)

        scored = []
        now = datetime.now()
        for mem in self.stream:
            # Recency score (exponential decay, half-life ~24 hours)
            hours_ago = (now - mem.timestamp).total_seconds() / 3600
            recency = 0.99 ** hours_ago

            # Relevance score (cosine similarity)
            relevance = self._cosine_similarity(query_embedding, mem.embedding)

            # Combined score: equal weighting
            score = recency + (mem.importance / 10.0) + relevance
            scored.append((mem, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [m for m, _ in scored[:k]]

    async def _rate_importance(self, content: str) -> float:
        """Use LLM to rate memory importance 1-10."""
        prompt = (
            "Rate the importance of this memory for an academic professional "
            "on a scale of 1-10.\n\n"
            f"Memory: {content}\n\n"
            "Consider: career impact, relationship significance, "
            "deadline urgency, knowledge value.\n"
            "Respond with only a number 1-10."
        )

        try:
            response = await self.llm.chat_async(
                [{"role": "user", "content": prompt}],
                max_tokens=8,
                temperature=0.0,
            )
            return float(response["content"].strip())
        except (ValueError, KeyError):
            return 5.0

    async def _reflect(self):
        """Generate higher-level insights from recent memories."""
        self._reflecting = True
        try:
            await self._do_reflect()
        finally:
            self._reflecting = False

    async def _do_reflect(self):
        """Internal reflection implementation."""
        recent = self.stream[-100:]
        memories_text = "\n".join(
            f"- {m.content}"
            for m in recent
            if m.memory_type != "reflection"
        )

        prompt = (
            "Given these recent memories, identify the 3 most salient "
            "high-level insights or patterns:\n\n"
            f"{memories_text}\n\n"
            "For each insight, write one sentence capturing what it reveals."
        )

        response = await self.llm.chat_async(
            [{"role": "user", "content": prompt}],
            max_tokens=256,
        )

        for line in response["content"].split("\n"):
            line = line.strip().lstrip("0123456789.)-").strip()
            if line:
                await self.add(line, memory_type="reflection")

    async def _embed(self, text: str) -> List[float]:
        """Generate embedding using real model with hash-based fallback.

        Tries litellm.aembedding() first. On failure, falls back to a
        lightweight hash-based approach for development without API keys.
        """
        # Check cache
        if text in self._embedding_cache:
            return self._embedding_cache[text]

        # Try real embeddings if not already known to be unavailable
        if self._use_real_embeddings is not False:
            try:
                import litellm
                response = await litellm.aembedding(
                    model=self._embedding_model,
                    input=[text],
                )
                embedding = response.data[0]["embedding"]
                self._use_real_embeddings = True
                if len(self._embedding_cache) < 1000:
                    self._embedding_cache[text] = embedding
                return embedding
            except Exception:
                self._use_real_embeddings = False

        # Fallback: hash-based bag-of-words
        return self._embed_hash(text)

    @staticmethod
    def _embed_hash(text: str) -> List[float]:
        """Lightweight hash-based embedding for development."""
        words = text.lower().split()
        dim = 64
        vec = [0.0] * dim
        for word in words:
            h = hash(word)
            for i in range(dim):
                vec[i] += ((h >> i) & 1) * 2 - 1
        magnitude = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / magnitude for x in vec]

    @staticmethod
    def _cosine_similarity(
        a: Optional[List[float]],
        b: Optional[List[float]],
    ) -> float:
        """Compute cosine similarity between two vectors."""
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a)) or 1.0
        mag_b = math.sqrt(sum(x * x for x in b)) or 1.0
        return dot / (mag_a * mag_b)
