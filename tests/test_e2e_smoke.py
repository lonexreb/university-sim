"""End-to-end smoke tests for the full simulation loop."""

import json
import os
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents import create_agents_from_config
from src.core.game_master import GameMaster
from src.core.simulation_engine import SimulationEngine
from src.metrics.coordination_metrics import MetricsTracker


# Minimal university config for fast testing (8 agents total)
MINI_CONFIG = {
    "name": "Test University",
    "type": "research_university",
    "success_metric": "research_output",
    "departments": ["CS", "Math"],
    "agents": {
        "professors": {
            "count": 2,
            "distribution": {"tenured": 0.5, "tenure_track": 0.5},
            "traits": ["dedicated"],
        },
        "students": {
            "count": 3,
            "distribution": {"phd": 0.34, "masters": 0.33, "undergraduate": 0.33},
            "traits": ["motivated"],
        },
        "staff": {
            "count": 1,
            "types": ["lab_manager"],
        },
        "it_staff": {
            "count": 1,
            "specializations": ["general"],
        },
        "management": {
            "count": 1,
            "roles": ["department_head"],
        },
    },
    "resources": {
        "research_funding_pool": 1000000,
    },
}


def _make_mock_llm():
    """Create a mock LLM that returns context-appropriate responses."""
    llm = MagicMock()

    async def _chat_side_effect(messages, **kwargs):
        # Combine all message contents for pattern matching
        all_text = " ".join(m.get("content", "") for m in messages)

        # Game Master resolution (check first — GM sends system + user msg)
        if "Game Master" in all_text and "ACTIONS TO RESOLVE" in all_text:
            return {
                "content": json.dumps([
                    {
                        "agent_id": "test",
                        "success": True,
                        "effects": {},
                        "narrative": "Action completed successfully.",
                    }
                ])
            }

        # Importance rating
        if "Rate the importance" in all_text:
            return {"content": "5"}

        # Action selection (check before plan — act prompt also contains "plan")
        if "AVAILABLE ACTIONS" in all_text:
            return {
                "content": json.dumps({
                    "action": "continue_work",
                    "parameters": {},
                    "reasoning": "Continuing steady progress",
                })
            }

        # Plan generation
        if "numbered list" in all_text.lower():
            return {"content": "1. Continue current work\n2. Review progress\n3. Collaborate with peers"}

        # Reflection
        if "high-level insights" in all_text.lower():
            return {"content": "1. Progress is steady.\n2. Collaboration is growing.\n3. Goals are on track."}

        # Default
        return {"content": "OK"}

    llm.chat_async = AsyncMock(side_effect=_chat_side_effect)
    return llm


@pytest.mark.asyncio
async def test_simulation_e2e_mock():
    """Full simulation loop with mock LLM — verifies wiring, not LLM quality."""
    mock_llm = _make_mock_llm()

    # Create all components
    agents = create_agents_from_config(MINI_CONFIG, mock_llm)
    game_master = GameMaster(mock_llm, MINI_CONFIG)
    metrics = MetricsTracker("research_output")

    engine = SimulationEngine(
        university_config=MINI_CONFIG,
        agents=agents,
        game_master=game_master,
        llm_gateway=mock_llm,
        metrics_tracker=metrics,
    )

    # Run 2 steps
    await engine.run(num_steps=2)

    # Verify structural correctness
    final = metrics.get_final_metrics()
    assert final["total_steps"] == 2
    assert "success_metric" in final
    assert "research" in final
    assert "network" in final
    assert "prestige" in final
    assert "coordination" in final
    assert "primary_score" in final

    # Messaging and task board initialized
    msg_stats = engine.message_router.get_stats()
    assert isinstance(msg_stats["total_messages"], int)

    task_stats = engine.task_board.get_stats()
    assert isinstance(task_stats["total_tasks"], int)

    # All agents exist and have memories from observations
    assert len(engine.agents) == len(agents)
    for agent in engine.agents.values():
        assert len(agent.memory.stream) >= 1


@pytest.mark.asyncio
async def test_simulation_e2e_agent_counts():
    """Verify factory creates correct number of agents from config."""
    mock_llm = _make_mock_llm()
    agents = create_agents_from_config(MINI_CONFIG, mock_llm)

    roles = [a.identity.role for a in agents]
    assert roles.count("professor") == 2
    assert roles.count("student") == 3
    assert roles.count("staff") == 1
    assert roles.count("it_staff") == 1
    assert roles.count("management") == 1
    assert len(agents) == 8


@pytest.mark.asyncio
async def test_simulation_e2e_coordination_actions_available():
    """Verify agents have coordination actions in their action lists."""
    mock_llm = _make_mock_llm()
    agents = create_agents_from_config(MINI_CONFIG, mock_llm)

    for agent in agents:
        all_actions = agent._get_all_actions()
        # All agents should have messaging
        assert "send_message" in all_actions
        assert "broadcast" in all_actions

        if agent.identity.role == "professor":
            assert "post_task" in all_actions
            assert "claim_task" in all_actions
            assert "complete_task" in all_actions
        elif agent.identity.role == "student":
            assert "post_task" not in all_actions
            assert "claim_task" in all_actions
        elif agent.identity.role == "management":
            assert "post_task" in all_actions
            assert "claim_task" not in all_actions


@pytest.mark.asyncio
async def test_simulation_e2e_template_traits():
    """Verify agents get traits from config templates."""
    mock_llm = _make_mock_llm()
    agents = create_agents_from_config(MINI_CONFIG, mock_llm)

    professors = [a for a in agents if a.identity.role == "professor"]
    for prof in professors:
        # Should have template traits merged with university traits
        assert len(prof.identity.traits) >= 1

    students = [a for a in agents if a.identity.role == "student"]
    for stu in students:
        assert len(stu.identity.traits) >= 1


@pytest.mark.skipif(
    not os.getenv("DASHSCOPE_API_KEY"),
    reason="Requires DASHSCOPE_API_KEY for real LLM calls",
)
@pytest.mark.asyncio
async def test_simulation_e2e_real_llm():
    """Smoke test with real Qwen API — 2 steps with 8 agents."""
    from src.llm.gateway import LLMGateway

    gateway = LLMGateway(default_provider="qwen")
    agents = create_agents_from_config(MINI_CONFIG, gateway)
    game_master = GameMaster(gateway, MINI_CONFIG)
    metrics = MetricsTracker("research_output")

    engine = SimulationEngine(
        university_config=MINI_CONFIG,
        agents=agents,
        game_master=game_master,
        llm_gateway=gateway,
        metrics_tracker=metrics,
    )

    await engine.run(num_steps=2)

    final = metrics.get_final_metrics()
    assert final["total_steps"] == 2
    assert len(engine.agents) == 8

    cost = gateway.get_cost_summary()
    assert cost["total_calls"] > 0
