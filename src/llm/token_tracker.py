"""Token usage and cost tracking across LLM providers."""

from dataclasses import dataclass, field
from typing import Dict
from datetime import datetime


@dataclass
class UsageRecord:
    """Single usage record for a provider/model combination."""

    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    calls: int = 0


class TokenTracker:
    """Track token usage and costs across all LLM providers."""

    def __init__(self):
        self.usage: Dict[str, UsageRecord] = {}
        self.history: list = []

    def record(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost: float,
    ):
        """Record a single LLM call's token usage."""
        key = f"{provider}/{model}"
        if key not in self.usage:
            self.usage[key] = UsageRecord()

        record = self.usage[key]
        record.input_tokens += input_tokens
        record.output_tokens += output_tokens
        record.cost_usd += cost
        record.calls += 1

        self.history.append(
            {
                "timestamp": datetime.now().isoformat(),
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost_usd": cost,
            }
        )

    def get_summary(self) -> Dict:
        """Get aggregated usage summary."""
        by_model = {}
        for key, record in self.usage.items():
            by_model[key] = {
                "input_tokens": record.input_tokens,
                "output_tokens": record.output_tokens,
                "cost_usd": record.cost_usd,
                "calls": record.calls,
            }

        total_cost = sum(r.cost_usd for r in self.usage.values())
        total_calls = sum(r.calls for r in self.usage.values())

        return {
            "by_model": by_model,
            "total_cost_usd": total_cost,
            "total_calls": total_calls,
        }

    def reset(self):
        """Reset all tracking data."""
        self.usage.clear()
        self.history.clear()
