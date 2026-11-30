"""Provider-agnostic LLM client with env-based model config, reasoning_effort,
rate-limit pacing, 429/5xx backoff retry, prompt-hash disk cache, and budget tracking.

Reads LLM_MODEL, LLM_EVAL_MODEL, LLM_API_KEY, LLM_BASE_URL, LLM_BUDGET_USD,
LLM_REASONING_EFFORT, LLM_REQUEST_DELAY_SEC, LLM_MAX_RETRIES from env.
NEVER hardcodes or logs API keys.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class QuotaExhaustedError(RuntimeError):
    """Raised when API returns persistent HTTP 429 (e.g. Free Tier daily RPD cap)."""


# Official per-1M token pricing (USD) & free-tier metadata (checked 2026-11-30 from Gemini API docs)
MODEL_PRICING_USD: dict[str, dict[str, Any]] = {
    "gemini-3.8-flash": {
        "input_per_1m": 0.75,
        "output_per_1m": 3.75,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí (giới hạn RPM/RPD theo AI Studio).",
    },
    "gemini-3.7-flash": {
        "input_per_1m": 0.75,
        "output_per_1m": 3.75,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí (giới hạn RPM/RPD theo tài khoản AI Studio).",
    },
    "gemini-3.6-flash": {
        "input_per_1m": 1.50,
        "output_per_1m": 7.50,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí (giới hạn RPM/RPD theo AI Studio).",
    },
    "gemini-4-hydrogen": {
        "input_per_1m": 1.50,
        "output_per_1m": 7.50,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí (Free of charge trên Free Tier; Paid Tier $1.50/$7.50 per 1M tokens).",
    },
    "gemini-4-argon": {
        "input_per_1m": 2.00,
        "output_per_1m": 10.00,
        "input_per_1m_next": 4.00,
        "output_per_1m_next": 20.00,
        "free_tier_available": False,
        "free_tier_note": "KHÔNG có gói miễn phí (Paid Tier only).",
    },
    "gemini-3.5-flash-lite": {
        "input_per_1m": 0.25,
        "output_per_1m": 1.50,
        "free_tier_available": True,
        "free_tier_note": "Có gói miễn phí với hạn mức cao.",
    },
}


def get_model_pricing(model_name: str) -> dict[str, Any]:
    key = (model_name or "").strip().lower()
    if key in MODEL_PRICING_USD:
        return MODEL_PRICING_USD[key]
    return {
        "input_per_1m": 1.50,
        "output_per_1m": 7.50,
        "free_tier_available": None,
        "free_tier_note": "Model chưa có trong bảng nội bộ; kiểm tra hạn mức tại aistudio.google.com/rate-limit.",
    }


@dataclass
class BudgetTracker:
    max_budget_usd: float
    total_calls: int = 0
    cache_hits: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    spent_usd: float = 0.0
    per_model_usage: dict[str, dict[str, int | float]] = field(default_factory=dict)

    def record_cache_hit(self, model: str) -> None:
        self.cache_hits += 1
        m = self.per_model_usage.setdefault(
            model, {"calls": 0, "cache_hits": 0, "input_tokens": 0, "output_tokens": 0, "spent_usd": 0.0}
        )
        m["cache_hits"] = int(m.get("cache_hits", 0)) + 1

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
            model, {"calls": 0, "cache_hits": 0, "input_tokens": 0, "output_tokens": 0, "spent_usd": 0.0}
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
        default_factory=lambda: float(os.getenv("LLM_REQUEST_DELAY_SEC", "10.0"))
    )
    max_retries: int = field(
        default_factory=lambda: int(os.getenv("LLM_MAX_RETRIES", "5"))
    )
    timeout_sec: float = field(
        default_factory=lambda: float(os.getenv("LLM_TIMEOUT_SEC", "120.0"))
    )
    cache_dir: Path = field(
        default_factory=lambda: Path(os.getenv("LLM_CACHE_DIR", "sources/llm_cache"))
    )
    use_cache: bool = True

    @property
    def is_configured(self) -> bool:
        return bool(self.model and self.api_key)

    @property
    def has_distinct_eval_model(self) -> bool:
        return bool(self.eval_model and self.eval_model != self.model)


def _extract_json_object(raw_text: str) -> Any:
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


def compute_prompt_hash(
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    reasoning_effort: str,
) -> str:
    canonical = json.dumps(
        {
            "model": model,
            "system": system_prompt,
            "user": user_prompt,
            "temperature": round(temperature, 3),
            "reasoning_effort": reasoning_effort,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


class OpenAICompatibleClient:
    """OpenAI-compatible client with prompt-hash disk cache, pacing delay, reasoning_effort,
    and 429/5xx backoff retry. Raises QuotaExhaustedError on persistent HTTP 429 so callers
    can save progress and resume next day without repeating completed prompts.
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

    def _cache_path(self, prompt_hash: str) -> Path:
        return self.config.cache_dir / f"{prompt_hash}.json"

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model_override: str | None = None,
        temperature: float = 0.2,
        reasoning_effort: str | None = None,
        bypass_cache: bool = False,
    ) -> Any:
        model = (model_override or self.config.model).strip()
        if not model or not self.config.api_key:
            raise RuntimeError("LLM_MODEL and LLM_API_KEY must be set in environment variables or .env")

        effort = (reasoning_effort if reasoning_effort is not None else self.config.reasoning_effort).strip().lower()
        p_hash = compute_prompt_hash(model, system_prompt, user_prompt, temperature, effort)

        # 1. Check prompt-hash cache for seamless resume after daily quota pause
        if self.config.use_cache and not bypass_cache:
            cpath = self._cache_path(p_hash)
            if cpath.exists():
                cached = json.loads(cpath.read_text(encoding="utf-8"))
                self.budget.record_cache_hit(model)
                logger.info("Cache HIT (%s) for model=%s — 0 API calls spent", p_hash, model)
                return cached["response"]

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
        if effort and effort != "unset" and not model.lower().startswith("gemma"):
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
                    backoff = (
                        retry_after
                        if retry_after is not None
                        else min(60.0, (5.0 * (2**attempt)) + random.uniform(0.5, 2.0))
                    )
                    err_body = resp.text[:350]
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
                    if resp.status_code == 429:
                        raise QuotaExhaustedError(
                            f"HTTP 429 quota/rate limit exhausted after {self.config.max_retries + 1} attempts "
                            f"for {model}: {err_body}"
                        )
                    raise httpx.HTTPStatusError(
                        f"HTTP {resp.status_code} after {self.config.max_retries + 1} attempts for {model}: {err_body}",
                        request=resp.request,
                        response=resp,
                    )

                if resp.status_code >= 400:
                    raise RuntimeError(f"HTTP {resp.status_code} from {model}: {resp.text[:400]}")

                data = resp.json()
                usage = data.get("usage", {})
                in_tok = int(usage.get("prompt_tokens", 0))
                out_tok = int(usage.get("completion_tokens", 0))
                self.budget.record(model=model, input_tokens=in_tok, output_tokens=out_tok)
                parsed = _extract_json_object(data["choices"][0]["message"]["content"])

                # Persist to prompt-hash cache immediately so resume skips completed prompts!
                if self.config.use_cache:
                    cpath = self._cache_path(p_hash)
                    cpath.parent.mkdir(parents=True, exist_ok=True)
                    cpath.write_text(
                        json.dumps(
                            {
                                "hash": p_hash,
                                "model": model,
                                "reasoning_effort": effort,
                                "input_tokens": in_tok,
                                "output_tokens": out_tok,
                                "response": parsed,
                            },
                            ensure_ascii=False,
                            indent=2,
                        ),
                        encoding="utf-8",
                    )
                return parsed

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
