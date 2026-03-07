"""Tests for the always-on simulation runner."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.api.services.always_on_runner import AlwaysOnRunner, UNIVERSITY_TYPES


class TestAlwaysOnRunner:
    """Unit tests for AlwaysOnRunner."""

    def test_init_defaults(self):
        runner = AlwaysOnRunner()
        assert runner.provider == "gemini"
        assert runner.step_interval == 60
        assert runner.steps_per_cycle == 216
        assert not runner._running

    def test_init_custom(self):
        runner = AlwaysOnRunner(
            provider="qwen", step_interval=30, steps_per_cycle=36, max_concurrent=1
        )
        assert runner.provider == "qwen"
        assert runner.step_interval == 30
        assert runner.steps_per_cycle == 36

    @pytest.mark.asyncio
    async def test_start_creates_tasks(self):
        runner = AlwaysOnRunner()
        with patch.object(runner, "_run_university_loop", new_callable=AsyncMock):
            await runner.start()
            assert runner._running
            assert len(runner._tasks) == 4
            for uni in UNIVERSITY_TYPES:
                assert uni in runner._tasks
            # Clean up
            await runner.stop()

    @pytest.mark.asyncio
    async def test_start_idempotent(self):
        runner = AlwaysOnRunner()
        with patch.object(runner, "_run_university_loop", new_callable=AsyncMock):
            await runner.start()
            tasks_before = dict(runner._tasks)
            await runner.start()  # Should no-op
            assert runner._tasks == tasks_before
            await runner.stop()

    @pytest.mark.asyncio
    async def test_stop(self):
        runner = AlwaysOnRunner()
        with patch.object(runner, "_run_university_loop", new_callable=AsyncMock):
            await runner.start()
            assert runner._running
            await runner.stop()
            assert not runner._running
            assert len(runner._tasks) == 0

    def test_get_status_not_running(self):
        runner = AlwaysOnRunner(provider="qwen")
        status = runner.get_status()
        assert status["running"] is False
        assert status["provider"] == "qwen"
        assert len(status["universities"]) == 4
        for uni_status in status["universities"].values():
            assert uni_status["state"] == "stopped"

    @pytest.mark.asyncio
    async def test_get_status_running(self):
        runner = AlwaysOnRunner()
        with patch.object(runner, "_run_university_loop", new_callable=AsyncMock):
            await runner.start()
            status = runner.get_status()
            assert status["running"] is True
            for uni_status in status["universities"].values():
                assert uni_status["state"] == "running"
            await runner.stop()

    def test_pause_resume(self):
        runner = AlwaysOnRunner()
        # Can't pause if not started (no tasks)
        assert runner.pause_university("tech_school") is False

    @pytest.mark.asyncio
    async def test_pause_resume_running(self):
        runner = AlwaysOnRunner()
        with patch.object(runner, "_run_university_loop", new_callable=AsyncMock):
            await runner.start()
            assert runner.pause_university("tech_school") is True
            status = runner.get_status()
            assert status["universities"]["tech_school"]["state"] == "paused"
            assert status["universities"]["business_school"]["state"] == "running"

            assert runner.resume_university("tech_school") is True
            status = runner.get_status()
            assert status["universities"]["tech_school"]["state"] == "running"

            # Resume already running -> False
            assert runner.resume_university("tech_school") is False
            await runner.stop()

    @pytest.mark.asyncio
    async def test_error_isolation(self):
        """One university crashing should not affect others."""
        runner = AlwaysOnRunner(step_interval=0)
        call_count = {"tech_school": 0}

        async def mock_loop(uni):
            if uni == "tech_school":
                call_count["tech_school"] += 1
                if call_count["tech_school"] == 1:
                    raise ValueError("Simulated crash")
            # Other universities just return immediately
            return

        with patch.object(runner, "_run_single_cycle", side_effect=mock_loop):
            runner._running = True
            # Run one iteration of the loop for tech_school
            # It should catch the error and not propagate
            try:
                # Run the loop but cancel after a short time
                task = asyncio.create_task(runner._run_university_loop("tech_school"))
                await asyncio.sleep(0.1)
                runner._running = False
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            except ValueError:
                pytest.fail("Error should have been caught, not propagated")

    def test_university_types(self):
        assert "tech_school" in UNIVERSITY_TYPES
        assert "business_school" in UNIVERSITY_TYPES
        assert "legacy_school" in UNIVERSITY_TYPES
        assert "commonwealth" in UNIVERSITY_TYPES
        assert len(UNIVERSITY_TYPES) == 4


class TestAlwaysOnConfig:
    """Test config integration."""

    def test_settings_defaults(self):
        from src.api.config import Settings

        s = Settings()
        assert s.always_on_provider == "gemini"
        assert s.always_on_interval == 60
        assert s.always_on_auto_start is False
        assert s.always_on_max_concurrent == 2
