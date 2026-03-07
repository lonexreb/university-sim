"""Tests for Supabase-backed agent memory persistence."""

from datetime import datetime
from unittest.mock import MagicMock, patch

from src.agents.base_agent import BaseAgent, AgentIdentity
from src.agents.memory import Memory, MemorySystem
from src.agents.supabase_store import SupabaseMemoryStore


def _make_mock_agent():
    """Create a mock agent with realistic state."""
    agent = MagicMock(spec=BaseAgent)
    agent.id = "agent_001"
    agent.identity = AgentIdentity(
        name="Prof_CS_0",
        role="professor",
        persona="A tenured professor in CS",
        goals=["Publish papers", "Mentor students"],
        traits=["research_focused", "collaborative"],
        department="CS",
        seniority=15,
    )
    agent.memory = MagicMock(spec=MemorySystem)
    agent.memory.stream = [
        Memory(
            id="mem_1",
            content="Published a paper on ML",
            importance=8.0,
            memory_type="observation",
            embedding=[0.1, 0.2, 0.3],
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
        ),
        Memory(
            id="mem_2",
            content="Secured NSF grant",
            importance=9.0,
            memory_type="observation",
            embedding=[0.4, 0.5, 0.6],
            timestamp=datetime(2026, 1, 2, 12, 0, 0),
        ),
        Memory(
            id="mem_3",
            content="Research is going well overall",
            importance=7.0,
            memory_type="reflection",
            embedding=None,
            timestamp=datetime(2026, 1, 3, 12, 0, 0),
        ),
    ]
    agent.relationships = {"agent_002": 0.8, "agent_003": -0.2}
    agent.current_plan = ["Write paper", "Submit grant"]
    agent.publications = [{"title": "ML paper"}]
    agent.grants = [{"name": "NSF"}]
    agent.advisees = ["student_1"]
    agent.courses = ["CS101"]
    agent.research_focus = ["ml"]
    return agent


def _make_mock_supabase():
    """Create a mock Supabase client."""
    sb = MagicMock()
    # Chain: sb.table("x").upsert(...).execute()
    table_mock = MagicMock()
    table_mock.upsert.return_value.execute.return_value = MagicMock(data=[])
    table_mock.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = MagicMock(data=[])
    table_mock.select.return_value.eq.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = MagicMock(data=[])
    table_mock.select.return_value.eq.return_value.eq.return_value.order.return_value.execute.return_value = MagicMock(data=[])
    table_mock.select.return_value.eq.return_value.in_.return_value.order.return_value.limit.return_value.execute.return_value = MagicMock(data=[])
    sb.table.return_value = table_mock
    return sb


class TestSupabaseMemoryStore:
    def test_save_agent_calls_upsert(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)
        agent = _make_mock_agent()

        store.save_agent(agent, "run_123", step=10)

        # Should call table() for agent_memory and agent_states
        assert sb.table.call_count >= 2

    def test_save_memories_batches(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)
        agent = _make_mock_agent()

        store._save_memories(agent, "run_123")

        # 3 memories, one batch
        upsert_call = sb.table.return_value.upsert
        assert upsert_call.called
        rows = upsert_call.call_args[0][0]
        assert len(rows) == 3
        assert rows[0]["content"] == "Published a paper on ML"
        assert rows[0]["importance"] == 8.0
        assert rows[0]["memory_id"] == "mem_1"

    def test_save_state_snapshot(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)
        agent = _make_mock_agent()

        store._save_state_snapshot(agent, "run_123", step=10)

        upsert_call = sb.table.return_value.upsert
        assert upsert_call.called
        data = upsert_call.call_args[0][0]
        assert data["agent_id"] == "agent_001"
        assert data["step"] == 10
        assert data["identity"]["name"] == "Prof_CS_0"
        assert data["relationships"]["agent_002"] == 0.8

    def test_save_all(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)
        agents = {
            "a1": _make_mock_agent(),
            "a2": _make_mock_agent(),
        }
        agents["a2"].id = "agent_002"

        store.save_all(agents, "run_123", step=5)

        # Should have made calls for both agents
        assert sb.table.call_count >= 4  # 2 agents * 2 tables each

    def test_load_agent_state_returns_none_when_empty(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)

        result = store.load_agent_state("agent_001", "run_123")
        assert result is None

    def test_load_agent_state_returns_data(self):
        sb = MagicMock()
        table_mock = MagicMock()
        sb.table.return_value = table_mock

        # Mock agent_states response
        state_data = {
            "identity": {"name": "Prof_CS_0", "role": "professor"},
            "relationships": {"agent_002": 0.5},
            "role_state": {"publications": [{"title": "Paper"}]},
            "current_plan": ["Write grant"],
            "step": 36,
        }
        table_mock.select.return_value.eq.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = MagicMock(data=[state_data])

        # Mock agent_memory response
        memory_data = [
            {"memory_id": "m1", "content": "Test memory", "importance": 7.0, "memory_type": "observation", "embedding": None, "created_at": "2026-01-01T00:00:00"},
        ]
        table_mock.select.return_value.eq.return_value.eq.return_value.order.return_value.execute.return_value = MagicMock(data=memory_data)

        store = SupabaseMemoryStore(sb)
        result = store.load_agent_state("agent_001", "run_123")

        assert result is not None
        assert result["identity"]["name"] == "Prof_CS_0"
        assert result["relationships"]["agent_002"] == 0.5
        assert result["step"] == 36

    def test_get_latest_run_returns_none_when_empty(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)

        result = store.get_latest_run_for_university("tech_school")
        assert result is None

    def test_get_latest_run_returns_id(self):
        sb = MagicMock()
        table_mock = MagicMock()
        sb.table.return_value = table_mock
        table_mock.select.return_value.eq.return_value.in_.return_value.order.return_value.limit.return_value.execute.return_value = MagicMock(
            data=[{"id": "run_abc"}]
        )

        store = SupabaseMemoryStore(sb)
        result = store.get_latest_run_for_university("tech_school")
        assert result == "run_abc"

    def test_save_empty_memory_stream(self):
        sb = _make_mock_supabase()
        store = SupabaseMemoryStore(sb)
        agent = _make_mock_agent()
        agent.memory.stream = []

        # Should not crash
        store._save_memories(agent, "run_123")


class TestBaseAgentRestoreState:
    def _make_real_agent(self):
        """Create a real (non-mock) agent subclass for testing restore."""
        from src.agents.professor import ProfessorAgent

        identity = AgentIdentity(
            name="Prof_Test",
            role="professor",
            persona="Test professor",
            goals=["Research"],
            traits=["focused"],
            department="CS",
            seniority=10,
        )
        llm = MagicMock()
        llm.chat_async = MagicMock()
        return ProfessorAgent(
            identity=identity,
            llm_gateway=llm,
            research_focus=["ml"],
        )

    def test_restore_memories(self):
        agent = self._make_real_agent()
        initial_count = len(agent.memory.stream)

        saved = {
            "memories": [
                {"memory_id": "m1", "content": "Old memory 1", "importance": 8.0, "memory_type": "observation", "created_at": "2026-01-01T12:00:00"},
                {"memory_id": "m2", "content": "Old memory 2", "importance": 6.0, "memory_type": "reflection", "created_at": "2026-01-02T12:00:00"},
            ],
            "relationships": {},
            "role_state": {},
        }
        agent.restore_state(saved)

        # Should have initial memories + 2 restored
        assert len(agent.memory.stream) == initial_count + 2
        assert agent.memory.stream[-2].content == "Old memory 1"
        assert agent.memory.stream[-1].importance == 6.0
        assert agent.memory.stream[-1].memory_type == "reflection"

    def test_restore_relationships(self):
        agent = self._make_real_agent()
        saved = {
            "memories": [],
            "relationships": {"other_agent": 0.7, "another": -0.3},
            "role_state": {},
        }
        agent.restore_state(saved)
        assert agent.relationships["other_agent"] == 0.7
        assert agent.relationships["another"] == -0.3

    def test_restore_role_state(self):
        agent = self._make_real_agent()
        saved = {
            "memories": [],
            "relationships": {},
            "role_state": {
                "publications": [{"title": "Restored paper"}],
                "grants": [{"name": "NSF restored"}],
                "research_focus": ["nlp", "cv"],
            },
        }
        agent.restore_state(saved)
        assert agent.publications == [{"title": "Restored paper"}]
        assert agent.grants == [{"name": "NSF restored"}]
        assert agent.research_focus == ["nlp", "cv"]

    def test_restore_plan(self):
        agent = self._make_real_agent()
        saved = {
            "memories": [],
            "relationships": {},
            "role_state": {},
            "current_plan": ["Step 1", "Step 2"],
        }
        agent.restore_state(saved)
        assert agent.current_plan == ["Step 1", "Step 2"]

    def test_restore_ignores_unknown_role_state_keys(self):
        agent = self._make_real_agent()
        saved = {
            "memories": [],
            "relationships": {},
            "role_state": {"nonexistent_field": "value"},
        }
        # Should not crash
        agent.restore_state(saved)
        assert not hasattr(agent, "nonexistent_field")
