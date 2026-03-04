"""Tests for agent creation and behavior."""

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents import (
    AgentIdentity,
    ProfessorAgent,
    StudentAgent,
    StaffAgent,
    ManagementAgent,
    ApplicantAgent,
    create_agents_from_config,
)


@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.chat_async = AsyncMock(
        return_value={
            "content": json.dumps({
                "action": "write_paper",
                "parameters": {"topic": "AI"},
                "reasoning": "Test",
            })
        }
    )
    return llm


@pytest.fixture
def professor_identity():
    return AgentIdentity(
        name="Dr. Smith",
        role="professor",
        persona="A tenured professor in Computer Science.",
        goals=["Publish papers", "Mentor students"],
        traits=["research_focused", "dedicated"],
        department="CS",
        seniority=15,
    )


@pytest.fixture
def student_identity():
    return AgentIdentity(
        name="Alice",
        role="student",
        persona="A PhD student in Computer Science.",
        goals=["Complete dissertation", "Publish research"],
        traits=["ambitious", "hardworking"],
        department="CS",
    )


def test_professor_creation(mock_llm, professor_identity):
    agent = ProfessorAgent(
        identity=professor_identity,
        llm_gateway=mock_llm,
        research_focus=["machine_learning"],
    )
    assert agent.identity.name == "Dr. Smith"
    assert agent.identity.role == "professor"
    assert "machine_learning" in agent.research_focus
    assert agent.id  # UUID should be set


def test_student_creation(mock_llm, student_identity):
    agent = StudentAgent(
        identity=student_identity,
        llm_gateway=mock_llm,
        level="phd",
        gpa=3.8,
    )
    assert agent.level == "phd"
    assert agent.gpa == 3.8


@pytest.mark.asyncio
async def test_professor_observe(mock_llm, professor_identity):
    agent = ProfessorAgent(
        identity=professor_identity, llm_gateway=mock_llm
    )
    env = {
        "deadlines": [{"type": "grant", "name": "NSF", "date": "2024-03-01"}],
        "interactions": [{"type": "advising_request", "from": "student_1"}],
        "announcements": [{"scope": "CS", "content": "Department meeting Friday"}],
    }
    obs = await agent.observe(env)
    assert "NSF" in obs
    assert "student_1" in obs


@pytest.mark.asyncio
async def test_professor_plan(mock_llm, professor_identity):
    mock_llm.chat_async.return_value = {
        "content": "1. Write paper on AI\n2. Submit grant proposal\n3. Meet with students"
    }
    agent = ProfessorAgent(
        identity=professor_identity, llm_gateway=mock_llm
    )
    plan = await agent.plan("Grant deadline approaching")
    assert len(plan) >= 1


@pytest.mark.asyncio
async def test_professor_act(mock_llm, professor_identity):
    mock_llm.chat_async.return_value = {
        "content": json.dumps({
            "action": "write_paper",
            "parameters": {"topic": "AI safety"},
            "reasoning": "Priority research area",
        })
    }
    agent = ProfessorAgent(
        identity=professor_identity, llm_gateway=mock_llm
    )
    action = await agent.act(
        ["Write paper on AI safety"], ["write_paper", "submit_grant"]
    )
    assert action["action"] == "write_paper"


def test_create_agents_from_config(mock_llm):
    """Test the factory function with a minimal config."""
    config = {
        "type": "tech_school",
        "name": "Test University",
        "success_metric": "research_output",
        "departments": ["CS", "Math"],
        "agents": {
            "professors": {
                "count": 2,
                "distribution": {"tenured": 0.5, "adjunct": 0.5},
                "traits": ["research_focused"],
            },
            "students": {
                "count": 3,
                "distribution": {"phd": 0.5, "masters": 0.5},
                "traits": ["ambitious"],
            },
            "staff": {"count": 1, "types": ["lab_manager"]},
            "it_staff": {"count": 1, "specializations": ["hpc_systems"]},
            "management": {"count": 1, "roles": ["dean"]},
        },
        "resources": {"research_funding_pool": 1000000},
    }

    agents = create_agents_from_config(config, mock_llm)
    assert len(agents) == 8  # 2 + 3 + 1 + 1 + 1

    roles = [a.identity.role for a in agents]
    assert roles.count("professor") == 2
    assert roles.count("student") == 3
    assert roles.count("staff") == 1
    assert roles.count("it_staff") == 1
    assert roles.count("management") == 1


def test_agent_relationship_update(mock_llm, professor_identity):
    agent = ProfessorAgent(
        identity=professor_identity, llm_gateway=mock_llm
    )
    agent.update_relationship("agent_123", 0.5)
    assert agent.relationships["agent_123"] == 0.5

    agent.update_relationship("agent_123", 0.3)
    assert agent.relationships["agent_123"] == 0.8

    # Should clamp to 1.0
    agent.update_relationship("agent_123", 0.5)
    assert agent.relationships["agent_123"] == 1.0
