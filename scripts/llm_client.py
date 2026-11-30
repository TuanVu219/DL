"""Provider-agnostic LLM client with env-based model config & strict budget tracking.

Reads LLM_MODEL, LLM_EVAL_MODEL, LLM_API_KEY, LLM_BASE_URL, LLM_MAX_BUDGET_USD from env.
Never hardcodes API keys or model names.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


@dataclass
class BudgetTracker:
    max_budget_usd: float
    input_cost_per_1m: float = 0.50
    output_cost_per_1m: float = 1.50
    total_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    spent_usd: float = 0.0

    def estimate_batch(self, num_calls: int, avg_in_tokens: int = 600, avg_out_tokens: int = 600) -> dict[str, float | int]:
        est_in = num_calls * avg_in_tokens
        est_out = num_calls * avg_out_tokens
        est_usd = (est_in / 1_000_000) * self.input_cost_per_1m + (est_out / 1_000_000) * self.output_cost_per_1m
        return {
            "estimated_calls": num_calls,
            "estimated_input_tokens": est_in,
            "estimated_output_tokens": est_out,
            "estimated_cost_usd": round(est_usd, 4),
            "max_budget_usd": self.max_budget_usd,
            "within_budget": (self.spent_usd + est_usd) <= self.max_budget_usd,
        }

    def record(self, input_tokens: int, output_tokens: int) -> None:
        self.total_calls += 1
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        delta = (input_tokens / 1_000_000) * self.input_cost_per_1m + (output_tokens / 1_000_000) * self.output_cost_per_1m
        self.spent_usd += delta
        if self.spent_usd > self.max_budget_usd:
            raise RuntimeError(
                f"LLM budget exceeded: spent ${self.spent_usd:.4f} > max ${self.max_budget_usd:.4f}. Stopping."
            )


@dataclass
class LLMConfig:
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "").strip())
    eval_model: str = field(default_factory=lambda: os.getenv("LLM_EVAL_MODEL", "").strip())
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "").strip())
    base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/"))
    max_budget_usd: float = field(
        default_factory=lambda: float(
            os.getenv("LLM_BUDGET_USD") or os.getenv("LLM_MAX_BUDGET_USD") or "5.0"
        )
    )

    @property
    def is_configured(self) -> bool:
        return bool(self.model and self.api_key)

    @property
    def has_distinct_eval_model(self) -> bool:
        return bool(self.eval_model and self.eval_model != self.model)


class OpenAICompatibleClient:
    """Calls any OpenAI-compatible chat completions endpoint configured via env vars."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()
        self.budget = BudgetTracker(max_budget_usd=self.config.max_budget_usd)

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model_override: str | None = None,
        temperature: float = 0.2,
    ) -> Any:
        model = (model_override or self.config.model).strip()
        if not model or not self.config.api_key:
            raise RuntimeError("LLM_MODEL and LLM_API_KEY must be set in environment variables or .env")

        url = f"{self.config.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        usage = data.get("usage", {})
        self.budget.record(
            int(usage.get("prompt_tokens", 0)),
            int(usage.get("completion_tokens", 0)),
        )
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
