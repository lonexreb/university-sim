"""Tests for the Generative Agents memory system."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.memory import Memory, MemorySystem


@pytest.fixture
def mock_llm():
    """Create a mock LLM gateway."""
    llm = MagicMock()
    llm.chat_async = AsyncMock(
        return_value={"content": "7"}
    )
    return llm


@pytest.fixture
def memory_system(mock_llm):
    return MemorySystem(mock_llm, reflection_threshold=5)


def test_memory_creation():
    """Test basic Memory dataclass."""
    mem = Memory(content="Test memory", importance=8.0)
    assert mem.content == "Test memory"
    assert mem.importance == 8.0
    assert mem.memory_type == "observation"
    assert mem.id  # UUID should be set


def test_sync_add(memory_system):
    """Test synchronous memory addition (no LLM calls)."""
    mem = memory_system.add_sync("I started working today")
    assert mem.content == "I started working today"
    assert mem.importance == 5.0  # Default importance
    assert len(memory_system.stream) == 1


@pytest.mark.asyncio
async def test_async_add(memory_system):
    """Test async memory addition with LLM importance rating."""
    mem = await memory_system.add("I got a major grant")
    assert mem.content == "I got a major grant"
    assert mem.importance == 7.0  # Mock returns "7"
    assert len(memory_system.stream) == 1


@pytest.mark.asyncio
async def test_retrieval(memory_system):
    """Test memory retrieval scoring."""
    # Add several memories
    memory_system.add_sync("Had coffee in the morning")
    memory_system.add_sync("Published a paper in Nature")
    memory_system.add_sync("Attended faculty meeting")
    memory_system.add_sync("Met new graduate student")

    results = await memory_system.retrieve("research publication", k=2)
    assert len(results) <= 2
    assert all(isinstance(m, Memory) for m in results)


def test_cosine_similarity():
    """Test cosine similarity computation."""
    a = [1.0, 0.0, 0.0]
    b = [1.0, 0.0, 0.0]
    assert MemorySystem._cosine_similarity(a, b) == pytest.approx(1.0)

    c = [0.0, 1.0, 0.0]
    assert MemorySystem._cosine_similarity(a, c) == pytest.approx(0.0)

    assert MemorySystem._cosine_similarity(None, a) == 0.0
    assert MemorySystem._cosine_similarity([], []) == 0.0


@pytest.mark.asyncio
async def test_reflection_trigger(memory_system):
    """Test that reflection is triggered after threshold memories."""
    # Threshold is 5 for this fixture
    memory_system.llm.chat_async.return_value = {
        "content": "1. Insight one\n2. Insight two\n3. Insight three"
    }

    for i in range(5):
        await memory_system.add(f"Memory {i}")

    # Should have 5 observations + reflection memories
    reflection_count = sum(
        1 for m in memory_system.stream if m.memory_type == "reflection"
    )
    assert reflection_count > 0
