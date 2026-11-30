"""Provider-agnostic LLM client with env-based model config, reasoning_effort,
rate-limit pacing, 429/5xx exponential-backoff retry, and strict budget tracking.

Reads LLM_MODEL, LLM_EVAL_MODEL, LLM_API_KEY, LLM_BASE_URL, LLM_BUDGET_USD,
LLM_REASONING_EFFORT, LLM_REQUEST_DELAY_SEC, LLM_MAX_RETRIES from env.
NEVER hardcodes or logs API keys.
"""

from __future__ import annotations

import json
import logging
import os
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Official per-1M token pricing (USD) & free-tier metadata (checked 2026-11-30 from Gemini API docs)
MODEL_PRICING_USD: dict[str, dict[str, Any]] = {
    "gemini-3.8-flash": {
        "input_per_1m": 0.75,         # Intro rate through 2026-12-31 ($1.50 from 2027-01-01)
        "output_per_1m": 3.75,        # Intro rate through 2026-12-31 ($7.50 from 2027-01-01)
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí (giới hạn RPM/RPD theo tài khoản AI Studio; dùng dữ liệu để cải thiện sản phẩm theo điều khoản Free Tier).",
    },
    "gemini-4-argon": {
        "input_per_1m": 2.00,         # Through 2026-11-30 ($4.00 starting 2026-12-01)
        "output_per_1m": 10.00,       # Through 2026-11-30 ($20.00 starting 2026-12-01)
        "input_per_1m_next": 4.00,
        "output_per_1m_next": 20.00,
        "free_tier_available": False,
        "free_tier_note": "KHÔNG có gói miễn phí (Paid Tier only). Giá $2/$10 hết ngày 30/11/2026; từ 01/12/2026 là $4/$20 mỗi 1M token.",
    },
    "gemini-4-hydrogen": {
        "input_per_1m": 0.50,
        "output_per_1m": 3.00,
        "free_tier_available": True,
        "free_tier_note": "Kiểm tra giới hạn RPM/RPD cụ thể trên AI Studio.",
    },
    "gemini-3.5-flash-lite": {
        "input_per_1m": 0.25,
        "output_per_1m": 1.50,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí với hạn mức cao hơn các dòng lớn.",
    },
}


def get_model_pricing(model_name: str) -> dict[str, Any]:
    key = (model_name or "").strip().lower()
    if key in MODEL_PRICING_USD:
        return MODEL_PRICING_USD[key]
    return {
        "input_per_1m": 2.50,
        "output_per_1m": 10.00,
        "free_tier_available": None,
        "free_tier_note": "Model chưa có trong bảng giá nội bộ; dùng mức ước tính thận trọng $2.50/$10.00 per 1M tokens.",
    }


@dataclass
class BudgetTracker:
    max_budget_usd: float
    total_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    spent_usd: float = 0.0
    per_model_usage: dict[str, dict[str, int | float]] = field(default_factory=dict)

    def record(self, model: str, input_tokens: int, output_tokens: int) -> None:
        pricing = get_model_pricing(model)
        delta = (
            (input_tokens / 1_000_000) * float(pricing["input_per_1m"])
            + (output_tokens / 1_000_000) * float(pricing["output_per_1m"])
        )
        self.total_calls += 1
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.spent_usd += delta

        m = self.per_model_usage.setdefault(
            model, {"calls": 0, "input_tokens": 0, "output_tokens": 0, "spent_usd": 0.0}
        )
        m["calls"] = int(m["calls"]) + 1
        m["input_tokens"] = int(m["input_tokens"]) + input_tokens
        m["output_tokens"] = int(m["output_tokens"]) + output_tokens
        m["spent_usd"] = round(float(m["spent_usd"]) + delta, 6)

        if self.spent_usd > self.max_budget_usd:
            raise RuntimeError(
                f"LLM budget exceeded: spent ${self.spent_usd:.4f} > max ${self.max_budget_usd:.4f}. Stopping."
            )


@dataclass
class LLMConfig:
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "").strip())
    eval_model: str = field(default_factory=lambda: os.getenv("LLM_EVAL_MODEL", "").strip())
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "").strip())
    base_url: str = field(
        default_factory=lambda: os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    )
    max_budget_usd: float = field(
        default_factory=lambda: float(
            os.getenv("LLM_BUDGET_USD") or os.getenv("LLM_MAX_BUDGET_USD") or "5.0"
        )
    )
    reasoning_effort: str = field(
        default_factory=lambda: os.getenv("LLM_REASONING_EFFORT", "low").strip().lower()
    )
    request_delay_sec: float = field(
        default_factory=lambda: float(os.getenv("LLM_REQUEST_DELAY_SEC", "4.0"))
    )
    max_retries: int = field(
        default_factory=lambda: int(os.getenv("LLM_MAX_RETRIES", "5"))
    )
    timeout_sec: float = field(
        default_factory=lambda: float(os.getenv("LLM_TIMEOUT_SEC", "60.0"))
    )

    @property
    def is_configured(self) -> bool:
        return bool(self.model and self.api_key)

    @property
    def has_distinct_eval_model(self) -> bool:
        return bool(self.eval_model and self.eval_model != self.model)


def _extract_json_object(raw_text: str) -> Any:
    """Parse JSON safely, stripping optional markdown ```json fences if present."""
    txt = raw_text.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt).strip()
    return json.loads(txt)


def _parse_retry_after(resp: httpx.Response) -> float | None:
    hdr = resp.headers.get("retry-after") or resp.headers.get("Retry-After")
    if not hdr:
        return None
    try:
        return max(1.0, float(hdr.strip()))
    except ValueError:
        return None


class OpenAICompatibleClient:
    """Calls any OpenAI-compatible chat completions endpoint (including Gemini OpenAI compat)
    with pacing delay, reasoning_effort='low', and 429/5xx exponential backoff retry.
    """

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()
        self.budget = BudgetTracker(max_budget_usd=self.config.max_budget_usd)
        self._last_request_ts: float = 0.0

    def _pace_request(self) -> None:
        if self.config.request_delay_sec <= 0 or self._last_request_ts == 0.0:
            return
        elapsed = time.monotonic() - self._last_request_ts
        wait_for = self.config.request_delay_sec - elapsed
        if wait_for > 0:
            logger.info("Rate-limit pacing: sleeping %.2fs before next LLM request", wait_for)
            time.sleep(wait_for)

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model_override: str | None = None,
        temperature: float = 0.2,
        reasoning_effort: str | None = None,
    ) -> Any:
        model = (model_override or self.config.model).strip()
        if not model or not self.config.api_key:
            raise RuntimeError("LLM_MODEL and LLM_API_KEY must be set in environment variables or .env")

        url = f"{self.config.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        effort = (reasoning_effort if reasoning_effort is not None else self.config.reasoning_effort).strip().lower()
        if effort and effort != "unset":
            payload["reasoning_effort"] = effort

        last_err: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            self._pace_request()
            self._last_request_ts = time.monotonic()
            try:
                with httpx.Client(timeout=self.config.timeout_sec) as client:
                    resp = client.post(url, headers=headers, json=payload)

                if resp.status_code == 429 or resp.status_code in (500, 502, 503, 504):
                    retry_after = _parse_retry_after(resp)
                    backoff = retry_after if retry_after is not None else min(60.0, (5.0 * (2**attempt)) + random.uniform(0.5, 2.0))
                    err_body = resp.text[:300]
                    if attempt < self.config.max_retries:
                        logger.warning(
                            "HTTP %d from %s (attempt %d/%d). Backing off %.1fs. Body: %s",
                            resp.status_code,
                            model,
                            attempt + 1,
                            self.config.max_retries + 1,
                            backoff,
                            err_body,
                        )
                        time.sleep(backoff)
                        continue
                    raise httpx.HTTPStatusError(
                        f"HTTP {resp.status_code} after {self.config.max_retries + 1} attempts for {model}: {err_body}",
                        request=resp.request,
                        response=resp,
                    )

                if resp.status_code >= 400:
                    # Do not expose headers/API key; surface concise API error body
                    raise RuntimeError(f"HTTP {resp.status_code} from {model}: {resp.text[:400]}")

                data = resp.json()
                usage = data.get("usage", {})
                self.budget.record(
                    model=model,
                    input_tokens=int(usage.get("prompt_tokens", 0)),
                    output_tokens=int(usage.get("completion_tokens", 0)),
                )
                content = data["choices"][0]["message"]["content"]
                return _extract_json_object(content)

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    backoff = min(45.0, (4.0 * (2**attempt)) + random.uniform(0.5, 1.5))
                    logger.warning(
                        "Network error calling %s (attempt %d/%d): %s. Retrying in %.1fs...",
                        model,
                        attempt + 1,
                        self.config.max_retries + 1,
                        type(exc).__name__,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                raise

        raise RuntimeError(f"LLM request failed for {model}: {last_err}")
