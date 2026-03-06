"""Tests for agent workspace persistence."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

from src.agents.workspace import AgentWorkspace, WorkspaceManager
from src.agents.memory import Memory


class TestAgentWorkspace:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.ws = AgentWorkspace("agent_001", Path(self.tmpdir))

    def test_save_load_identity(self):
        identity = MagicMock()
        identity.name = "Prof_CS_0"
        identity.role = "professor"
        identity.persona = "A tenured professor"
        identity.goals = ["Publish papers"]
        identity.traits = ["research_focused"]
        identity.department = "CS"
        identity.seniority = 15

        self.ws.save_identity(identity)
        loaded = self.ws.load_identity()
        assert loaded["name"] == "Prof_CS_0"
        assert loaded["role"] == "professor"
        assert loaded["department"] == "CS"

    def test_save_load_memory(self):
        from datetime import datetime
        memories = [
            Memory(content="First memory", importance=8.0, timestamp=datetime.now()),
            Memory(content="Second memory", importance=3.0, timestamp=datetime.now()),
        ]
        self.ws.save_memory(memories)
        loaded = self.ws.load_memory()
        assert len(loaded) == 2
        assert loaded[0]["content"] == "First memory"
        assert loaded[0]["importance"] == 8.0

    def test_save_load_state(self):
        state = {"publications": [{"title": "ML paper"}], "gpa": 3.8}
        self.ws.save_state(state)
        loaded = self.ws.load_state()
        assert loaded["gpa"] == 3.8

    def test_save_load_relationships(self):
        rels = {"agent_002": 0.8, "agent_003": -0.2}
        self.ws.save_relationships(rels)
        loaded = self.ws.load_relationships()
        assert loaded["agent_002"] == 0.8

    def test_exists(self):
        assert not self.ws.exists()
        identity = MagicMock()
        identity.name = "Test"
        identity.role = "student"
        identity.persona = ""
        identity.goals = []
        identity.traits = []
        identity.department = None
        identity.seniority = 0
        self.ws.save_identity(identity)
        assert self.ws.exists()

    def test_load_missing_returns_none(self):
        assert self.ws.load_identity() is None
        assert self.ws.load_memory() is None
        assert self.ws.load_state() is None
        assert self.ws.load_relationships() is None


class TestWorkspaceManager:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.mgr = WorkspaceManager(Path(self.tmpdir))

    def test_list_agents_empty(self):
        assert self.mgr.list_agents() == []

    def test_save_and_list(self):
        agent = MagicMock()
        agent.id = "agent_x"
        agent.identity.name = "Prof"
        agent.identity.role = "professor"
        agent.identity.persona = "test"
        agent.identity.goals = []
        agent.identity.traits = []
        agent.identity.department = "CS"
        agent.identity.seniority = 5
        agent.memory.stream = []
        agent.relationships = {}
        agent.current_plan = []
        agent.publications = []
        agent.grants = []
        agent.advisees = []
        agent.courses = []
        agent.research_focus = ["ml"]

        self.mgr.save_agent(agent)
        assert "agent_x" in self.mgr.list_agents()

    def test_save_all_and_load_all(self):
        agents = {}
        for i in range(3):
            agent = MagicMock()
            agent.id = f"a_{i}"
            agent.identity.name = f"Agent_{i}"
            agent.identity.role = "student"
            agent.identity.persona = "test"
            agent.identity.goals = []
            agent.identity.traits = []
            agent.identity.department = "Math"
            agent.identity.seniority = 0
            agent.memory.stream = []
            agent.relationships = {}
            agent.current_plan = []
            agent.level = "phd"
            agent.gpa = 3.5
            agent.courses_enrolled = []
            agent.advisor_id = None
            agent.skills = []
            agents[agent.id] = agent

        self.mgr.save_all(agents)
        loaded = self.mgr.load_all()
        assert len(loaded) == 3
        assert all(d["identity"]["role"] == "student" for d in loaded.values())
