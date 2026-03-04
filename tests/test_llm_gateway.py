"""Tests for the LLM gateway (unit tests with no real API calls)."""

import pytest

from src.llm.gateway import LLMGateway, ProviderConfig
from src.llm.token_tracker import TokenTracker


class TestTokenTracker:
    def test_record_and_summary(self):
        tracker = TokenTracker()
        tracker.record("claude", "claude-3", 100, 50, 0.05)
        tracker.record("claude", "claude-3", 200, 100, 0.10)

        summary = tracker.get_summary()
        assert summary["total_cost_usd"] == pytest.approx(0.15)
        assert summary["total_calls"] == 2
        assert "claude/claude-3" in summary["by_model"]
        assert summary["by_model"]["claude/claude-3"]["input_tokens"] == 300

    def test_multiple_providers(self):
        tracker = TokenTracker()
        tracker.record("claude", "claude-3", 100, 50, 0.05)
        tracker.record("qwen", "qwen-plus", 200, 100, 0.01)

        summary = tracker.get_summary()
        assert summary["total_cost_usd"] == pytest.approx(0.06)
        assert summary["total_calls"] == 2
        assert len(summary["by_model"]) == 2

    def test_reset(self):
        tracker = TokenTracker()
        tracker.record("claude", "claude-3", 100, 50, 0.05)
        tracker.reset()

        summary = tracker.get_summary()
        assert summary["total_cost_usd"] == 0.0
        assert summary["total_calls"] == 0


class TestProviderConfig:
    def test_provider_configs_exist(self):
        """Verify all expected providers are configured."""
        assert "claude" in LLMGateway.PROVIDERS
        assert "qwen" in LLMGateway.PROVIDERS
        assert "kimi" in LLMGateway.PROVIDERS
        assert "gemini" in LLMGateway.PROVIDERS

    def test_provider_config_fields(self):
        """Verify provider configs have required fields."""
        for name, config in LLMGateway.PROVIDERS.items():
            assert config.name == name
            assert config.model
            assert config.api_key_env
            assert config.max_context > 0
            assert config.cost_per_1k_input >= 0
            assert config.cost_per_1k_output >= 0


class TestLLMGateway:
    def test_initialization(self):
        gateway = LLMGateway(default_provider="claude")
        assert gateway.default_provider == "claude"
        assert gateway.enable_fallback is True

    def test_switch_provider(self):
        gateway = LLMGateway(default_provider="claude")
        gateway.switch_provider("qwen")
        assert gateway.default_provider == "qwen"

    def test_switch_invalid_provider(self):
        gateway = LLMGateway(default_provider="claude")
        with pytest.raises(ValueError, match="Unknown provider"):
            gateway.switch_provider("nonexistent")

    def test_cost_summary_empty(self):
        gateway = LLMGateway(default_provider="claude")
        summary = gateway.get_cost_summary()
        assert summary["total_cost_usd"] == 0.0
        assert summary["total_calls"] == 0
