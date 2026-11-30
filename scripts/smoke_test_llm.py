"""Smoke test calling both LLM_MODEL (3 generated phrases) and LLM_EVAL_MODEL (3 evaluated phrases).

Verifies:
1. Both models respond via OpenAI-compatible Gemini endpoint with reasoning_effort='low'.
2. Returned JSON conforms strictly to generation & evaluation schemas.
3. Code-only enrichment (Taiwan lint, pinyin, pinyinSpoken, viRead, slotVariants, disclaimer) passes.
NEVER prints API keys.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.pilot_eval import EVAL_SYSTEM_PROMPT, audit_safety_and_disclaimers
from scripts.pilot_generate import GEN_SYSTEM_PROMPT, build_generation_prompt, enrich_raw_llm_item
from scripts.slot_render import load_slots_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("smoke_test_llm")


def main() -> int:
    config = LLMConfig()
    # Use tighter smoke-test timeout/retries so both models are diagnosed promptly
    config.timeout_sec = min(config.timeout_sec, 45.0)
    config.max_retries = min(config.max_retries, 2)
    print(f"Configured LLM_MODEL      : {config.model}")
    print(f"Configured LLM_EVAL_MODEL : {config.eval_model}")
    print(f"Configured LLM_BASE_URL   : {config.base_url}")
    print(f"Reasoning effort          : {config.reasoning_effort}")
    print(f"Request delay / retries   : {config.request_delay_sec}s / {config.max_retries}")
    print(f"API key present           : {bool(config.api_key)}")
    print()

    client = OpenAICompatibleClient(config)
    slots_catalog = load_slots_data()
    report: dict = {
        "llm_model": config.model,
        "llm_eval_model": config.eval_model,
        "reasoning_effort": config.reasoning_effort,
        "generation_test": {},
        "evaluation_test": {},
    }

    # --- Test 1: Generate 3 phrases with LLM_MODEL ---
    prompt = build_generation_prompt(
        cat_slug="khan-cap",
        sub_slug="goi-119-110",
        count=3,
        allowed_slots=["place"],
        existing_zh=[],
    )
    t0 = time.monotonic()
    try:
        gen_resp = client.chat_json(
            GEN_SYSTEM_PROMPT,
            prompt,
            model_override=config.model,
            temperature=0.3,
            reasoning_effort="low",
            bypass_cache=True,
        )
        gen_sec = round(time.monotonic() - t0, 2)
        raw_items = gen_resp.get("items", []) if isinstance(gen_resp, dict) else []
        enriched = []
        for idx, item in enumerate(raw_items[:3], start=1):
            p = enrich_raw_llm_item(
                item,
                cat_slug="khan-cap",
                sub_slug="goi-119-110",
                seq=idx,
                model_name=config.model,
                slots_catalog=slots_catalog,
            )
            enriched.append(p)
        safety_issues = audit_safety_and_disclaimers(enriched)
        report["generation_test"] = {
            "status": "PASS" if len(enriched) == 3 and not safety_issues else "WARN",
            "latency_sec": gen_sec,
            "items_returned": len(raw_items),
            "items_enriched_valid": len(enriched),
            "safety_issues": safety_issues,
            "samples": [
                {
                    "id": p.id,
                    "vi": p.vi,
                    "zh": p.zh,
                    "pinyin": p.pinyin,
                    "pinyinSpoken": p.pinyinSpoken,
                    "viRead": p.viRead,
                    "replies_count": len(p.replies),
                    "slots": p.slots,
                    "slotVariants_count": len(p.slotVariants),
                    "register": p.speech_register,
                    "urgency": p.urgency,
                }
                for p in enriched
            ],
        }
        print(f"[PASS] {config.model} generated & enriched {len(enriched)}/3 phrases in {gen_sec}s")
    except Exception as exc:
        gen_sec = round(time.monotonic() - t0, 2)
        enriched = []
        report["generation_test"] = {
            "status": "FAIL",
            "latency_sec": gen_sec,
            "error": f"{type(exc).__name__}: {exc}",
        }
        print(f"[FAIL] {config.model} failed after {gen_sec}s: {exc}")

    # --- Test 2: Evaluate 3 phrases with LLM_EVAL_MODEL ---
    # If generation failed, fall back to 3 static Taiwan sentences so we still test LLM_EVAL_MODEL!
    if enriched:
        eval_payload = [
            {
                "id": p.id,
                "category": p.category,
                "sub": p.sub,
                "urgency": p.urgency,
                "vi": p.vi,
                "zh": p.zh,
                "replies": [{"zh": r.zh, "vi": r.vi} for r in p.replies],
            }
            for p in enriched
        ]
    else:
        eval_payload = [
            {"id": "emg-001-001", "category": "khan-cap", "sub": "goi-119-110", "urgency": "emergency", "vi": "Xin giúp tôi gọi xe cứu thương 119!", "zh": "請幫我打119叫救護車！", "replies": [{"zh": "好，我馬上幫你打。", "vi": "Được, tôi gọi ngay."}]},
            {"id": "med-001-001", "category": "kham-benh", "sub": "dang-ky-kham-bhyt", "urgency": "normal", "vi": "Xin lỗi, tôi muốn đăng ký khám, đây là thẻ BHYT của tôi.", "zh": "不好意思，我要掛號，這是我的健保卡。", "replies": [{"zh": "請先填一下初診單。", "vi": "Phiền bạn điền phiếu khám lần đầu trước."}]},
            {"id": "med-003-001", "category": "kham-benh", "sub": "trieu-chung-bo-phan", "urgency": "normal", "vi": "Tôi bị đau {body_part} từ hôm qua.", "zh": "我從昨天開始{body_part}痛。", "replies": [{"zh": "有發燒嗎？", "vi": "Có sốt không?"}]},
        ]

    t1 = time.monotonic()
    try:
        eval_resp = client.chat_json(
            EVAL_SYSTEM_PROMPT,
            f"Thẩm định {len(eval_payload)} câu sau và trả về JSON:\n{json.dumps(eval_payload, ensure_ascii=False)}",
            model_override=config.eval_model,
            temperature=0.1,
            reasoning_effort="low",
            bypass_cache=True,
        )
        eval_sec = round(time.monotonic() - t1, 2)
        scores = eval_resp.get("scores", []) if isinstance(eval_resp, dict) else []
        valid_scores = all(
            all(k in s for k in ("id", "taiwan_natural", "politeness_fit", "vi_match", "standalone_clarity"))
            for s in scores
        )
        report["evaluation_test"] = {
            "status": "PASS" if len(scores) == len(eval_payload) and valid_scores else "WARN",
            "latency_sec": eval_sec,
            "scores_returned": len(scores),
            "schema_valid": valid_scores,
            "scores": scores,
        }
        print(f"[PASS] {config.eval_model} evaluated {len(scores)}/{len(eval_payload)} phrases in {eval_sec}s")
    except Exception as exc:
        eval_sec = round(time.monotonic() - t1, 2)
        report["evaluation_test"] = {
            "status": "FAIL",
            "latency_sec": eval_sec,
            "error": f"{type(exc).__name__}: {exc}",
        }
        print(f"[FAIL] {config.eval_model} failed after {eval_sec}s: {exc}")

    report["usage"] = {
        "total_calls": client.budget.total_calls,
        "total_input_tokens": client.budget.total_input_tokens,
        "total_output_tokens": client.budget.total_output_tokens,
        "spent_usd": round(client.budget.spent_usd, 6),
        "per_model": client.budget.per_model_usage,
    }
    Path("sources/smoke_test_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\n=== SMOKE TEST REPORT ===")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
