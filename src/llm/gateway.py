"""
Multi-provider LLM gateway with backend switching for benchmarking.
Uses LiteLLM as the abstraction layer for unified API access.
"""

import os
import asyncio
from dataclasses import dataclass
from typing import List, Dict, Optional, Any

import litellm
from litellm import completion
from tenacity import retry, stop_after_attempt, wait_exponential

from .token_tracker import TokenTracker

# Suppress litellm debug logs
litellm.set_verbose = False


@dataclass
class ProviderConfig:
    """Configuration for a single LLM provider."""

    name: str
    model: str
    api_key_env: str
    base_url: Optional[str] = None
    max_context: int = 128000
    cost_per_1k_input: float = 0.001
    cost_per_1k_output: float = 0.002


class LLMGateway:
    """Production-ready LLM gateway for multi-agent simulation benchmarking.

    Supports Qwen, Kimi, Gemini, and Claude with automatic fallback
    and cost tracking. Use switch_provider() to change backends for
    A/B testing and benchmarking.
    """

    PROVIDERS = {
        "qwen": ProviderConfig(
            name="qwen",
            model="openai/qwen-plus",
            api_key_env="DASHSCOPE_API_KEY",
            base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            max_context=128000,
            cost_per_1k_input=0.0008,
            cost_per_1k_output=0.002,
        ),
        "kimi": ProviderConfig(
            name="kimi",
            model="openai/kimi-k2-0711-preview",
            api_key_env="MOONSHOT_API_KEY",
            base_url="https://api.moonshot.ai/v1",
            max_context=256000,
            cost_per_1k_input=0.0015,
            cost_per_1k_output=0.005,
        ),
        "gemini": ProviderConfig(
            name="gemini",
            model="gemini/gemini-2.5-flash",
            api_key_env="GOOGLE_API_KEY",
            base_url=None,
            max_context=1000000,
            cost_per_1k_input=0.075,
            cost_per_1k_output=0.30,
        ),
        "claude": ProviderConfig(
            name="claude",
            model="anthropic/claude-sonnet-4-5-20250929",
            api_key_env="ANTHROPIC_API_KEY",
            base_url=None,
            max_context=200000,
            cost_per_1k_input=3.0,
            cost_per_1k_output=15.0,
        ),
    }

    def __init__(
        self,
        default_provider: str = "claude",
        enable_fallback: bool = True,
    ):
        self.default_provider = default_provider
        self.enable_fallback = enable_fallback
        self.tracker = TokenTracker()
        self._validate_api_keys()

    def _validate_api_keys(self):
        """Warn about missing API keys."""
        for name, config in self.PROVIDERS.items():
            key = os.getenv(config.api_key_env)
            if not key:
                print(f"Warning: {config.api_key_env} not set for {name}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=30))
    def chat(
        self,
        messages: List[Dict[str, str]],
        provider: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs,
    ) -> Dict[str, Any]:
        """Synchronous chat with automatic fallback across providers."""
        provider = provider or self.default_provider
        providers_to_try = [provider]

        if self.enable_fallback:
            providers_to_try.extend(
                [p for p in self.PROVIDERS if p != provider]
            )

        last_error = None
        for prov_name in providers_to_try:
            config = self.PROVIDERS.get(prov_name)
            if not config:
                continue

            try:
                call_kwargs: Dict[str, Any] = {
                    "model": config.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    **kwargs,
                }
                if config.base_url:
                    call_kwargs["api_base"] = config.base_url

                response = completion(**call_kwargs)

                # Track usage
                if hasattr(response, "usage") and response.usage:
                    cost = (
                        response.usage.prompt_tokens
                        / 1000
                        * config.cost_per_1k_input
                        + response.usage.completion_tokens
                        / 1000
                        * config.cost_per_1k_output
                    )
                    self.tracker.record(
                        prov_name,
                        config.model,
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens,
                        cost,
                    )

                return {
                    "content": response.choices[0].message.content,
                    "provider": prov_name,
                    "model": response.model,
                    "usage": {
                        "prompt_tokens": getattr(
                            response.usage, "prompt_tokens", 0
                        ),
                        "completion_tokens": getattr(
                            response.usage, "completion_tokens", 0
                        ),
                    },
                }
            except Exception as e:
                last_error = e
                if not self.enable_fallback:
                    raise
                continue

        raise last_error or Exception("All providers failed")

    async def chat_async(
        self,
        messages: List[Dict[str, str]],
        **kwargs,
    ) -> Dict[str, Any]:
        """Async chat for parallel agent calls."""
        return await asyncio.to_thread(self.chat, messages, **kwargs)

    def switch_provider(self, provider: str):
        """Switch default provider for benchmarking."""
        if provider not in self.PROVIDERS:
            raise ValueError(
                f"Unknown provider: {provider}. "
                f"Available: {list(self.PROVIDERS.keys())}"
            )
        self.default_provider = provider

    def get_cost_summary(self) -> Dict:
        """Get current cost and usage summary."""
        return self.tracker.get_summary()
