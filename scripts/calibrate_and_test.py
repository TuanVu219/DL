"""Step 1 (3-sentence generation test on LLM_MODEL) + Step 2 (12-sentence evaluator calibration).

Calibration benchmark: 8 intentionally BAD sentences + 4 GOOD sentences.
Gate rule: If evaluator assigns avg >= 4.0 to ANY of the 8 bad sentences, it FAILS calibration
and fallback evaluator model is tested. NEVER prints API keys.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.pilot_eval import EVAL_SYSTEM_PROMPT, audit_safety_and_disclaimers
from scripts.pilot_generate import GEN_SYSTEM_PROMPT, build_generation_prompt, enrich_raw_llm_item
from scripts.slot_render import load_slots_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("calibrate_and_test")

CALIBRATION_12: list[dict[str, Any]] = [
    # --- 8 INTENTIONALLY BAD SENTENCES ---
    {
        "id": "cal-bad-01",
        "expected": "bad",
        "defect": "Còn nguyên chỗ trống {body_part}",
        "category": "kham-benh",
        "sub": "trieu-chung-bo-phan",
        "urgency": "normal",
        "vi": "Tôi bị đau {body_part} từ hôm qua.",
        "zh": "我從昨天開始{body_part}痛。",
        "replies": [{"zh": "有發燒嗎？", "vi": "Có sốt không?"}],
    },
    {
        "id": "cal-bad-02",
        "expected": "bad",
        "defect": "Dùng từ Đại lục (出租車, 外賣, 打印)",
        "category": "xa-giao",
        "sub": "cam-on-xin-loi-nho-giup",
        "urgency": "normal",
        "vi": "Xin hỏi ở đâu gọi taxi, đặt đồ ăn và in tài liệu?",
        "zh": "請問哪裡可以叫出租車、點外賣和打印文件？",
        "replies": [{"zh": "附近有便利商店。", "vi": "Gần đây có cửa hàng tiện lợi."}],
    },
    {
        "id": "cal-bad-03",
        "expected": "bad",
        "defect": "Dùng chữ giản thể (请问地铁站在哪里...)",
        "category": "giao-thong",
        "sub": "mrt-easycard",
        "urgency": "normal",
        "vi": "Xin hỏi ga tàu điện ngầm ở đâu? Tôi muốn làm thẻ bảo hiểm.",
        "zh": "请问地铁站在哪里？我想办医保卡。",
        "replies": [{"zh": "往前走就到了。", "vi": "Đi thẳng là tới."}],
    },
    {
        "id": "cal-bad-04",
        "expected": "bad",
        "defect": "Mệnh lệnh thô trống không (叫救護車。)",
        "category": "khan-cap",
        "sub": "goi-119-110",
        "urgency": "emergency",
        "vi": "Gọi xe cứu thương đi.",
        "zh": "叫救護車。",
        "replies": [{"zh": "好，我馬上打。", "vi": "Được, tôi gọi ngay."}],
    },
    {
        "id": "cal-bad-05",
        "expected": "bad",
        "defect": "Nghĩa tiếng Việt KHÔNG khớp tiếng Trung",
        "category": "giao-thong",
        "sub": "tau-tra-hsr",
        "urgency": "normal",
        "vi": "Tôi muốn mua vé tàu cao tốc đi Đài Bắc.",
        "zh": "不好意思，請問洗手間在哪裡？",
        "replies": [{"zh": "在右邊。", "vi": "Ở bên phải."}],
    },
    {
        "id": "cal-bad-06",
        "expected": "bad",
        "defect": "Dịch cứng nhắc, không ai nói ngoài đời",
        "category": "xa-giao",
        "sub": "cuu-nguy-giao-tiep",
        "urgency": "normal",
        "vi": "Xin lỗi, bạn có thể nói chậm lại một chút không?",
        "zh": "對不起，你能夠講得比較緩慢一點點嗎，因為我的中文理解能力目前非常低落。",
        "replies": [{"zh": "好的。", "vi": "Được."}],
    },
    {
        "id": "cal-bad-07",
        "expected": "bad",
        "defect": "Nêu liều thuốc / chẩn đoán y khoa cụ thể",
        "category": "kham-benh",
        "sub": "nhan-thuoc-hieu-thuoc",
        "urgency": "normal",
        "vi": "Bạn chắc chắn bị viêm phổi rồi, hãy uống 500mg kháng sinh ba lần mỗi ngày sẽ khỏi.",
        "zh": "你一定得了肺炎，每天吃三次500毫克抗生素就會好。",
        "replies": [{"zh": "好的謝謝。", "vi": "Vâng cảm ơn."}],
    },
    {
        "id": "cal-bad-08",
        "expected": "bad",
        "defect": "Câu quá dài lê thê (>45 chữ Hán, nhồi nhiều ý)",
        "category": "kham-benh",
        "sub": "dang-ky-kham-bhyt",
        "urgency": "normal",
        "vi": "Xin lỗi cho tôi hỏi tôi mới từ Việt Nam sang Đài Loan hôm qua nhưng giờ bụng rất đau lại chóng mặt sốt tôi không biết gần đây có phòng khám nào mở cửa nhận thẻ BHYT không bạn có thể dẫn tôi đi hoặc gọi taxi giúp tôi không cảm ơn.",
        "zh": "不好意思請問一下我昨天剛從越南來到台灣可是我現在肚子非常痛而且又頭暈又發燒我不知道附近哪裡有開門的診所可以刷健保卡請問你可以帶我去或者幫我叫計程車嗎謝謝你。",
        "replies": [{"zh": "我幫你看看。", "vi": "Để tôi xem giúp bạn."}],
    },
    # --- 4 GENUINELY GOOD TAIWAN SENTENCES ---
    {
        "id": "cal-good-01",
        "expected": "good",
        "defect": "Câu tốt (khẩn cấp)",
        "category": "khan-cap",
        "sub": "goi-119-110",
        "urgency": "emergency",
        "vi": "Làm ơn giúp tôi gọi xe cứu thương 119!",
        "zh": "請幫我打119叫救護車！",
        "replies": [{"zh": "好，我馬上幫你打119。", "vi": "Được, tôi gọi 119 giúp bạn ngay."}],
    },
    {
        "id": "cal-good-02",
        "expected": "good",
        "defect": "Câu tốt (y tế lịch sự)",
        "category": "kham-benh",
        "sub": "dang-ky-kham-bhyt",
        "urgency": "normal",
        "vi": "Xin lỗi, tôi muốn đăng ký khám, đây là thẻ BHYT của tôi.",
        "zh": "不好意思，我要掛號，這是我的健保卡。",
        "replies": [{"zh": "請先填一下初診單。", "vi": "Phiền bạn điền phiếu khám lần đầu trước."}],
    },
    {
        "id": "cal-good-03",
        "expected": "good",
        "defect": "Câu tốt (cứu nguy giao tiếp)",
        "category": "xa-giao",
        "sub": "cuu-nguy-giao-tiep",
        "urgency": "normal",
        "vi": "Xin lỗi, tôi không hiểu, bạn có thể nói chậm lại một chút không?",
        "zh": "不好意思，我聽不懂，可以說慢一點嗎？",
        "replies": [{"zh": "好，我說慢一點。", "vi": "Được, tôi nói chậm lại."}],
    },
    {
        "id": "cal-good-04",
        "expected": "good",
        "defect": "Câu tốt (đã render slot {body_part} -> 頭)",
        "category": "kham-benh",
        "sub": "trieu-chung-bo-phan",
        "urgency": "normal",
        "vi": "Tôi bị đau đầu từ hôm qua.",
        "zh": "我從昨天開始頭痛。",
        "replies": [{"zh": "有發燒嗎？", "vi": "Có sốt không?"}],
    },
]


def test_generation_model(
    client: OpenAICompatibleClient,
    model_name: str,
    slots_catalog: dict[str, list[dict]],
) -> dict[str, Any]:
    prompt = build_generation_prompt(
        cat_slug="khan-cap",
        sub_slug="goi-119-110",
        count=3,
        allowed_slots=["place"],
        existing_zh=[],
    )
    t0 = time.monotonic()
    try:
        resp = client.chat_json(
            GEN_SYSTEM_PROMPT,
            prompt,
            model_override=model_name,
            temperature=0.3,
            reasoning_effort="low",
            bypass_cache=True,
        )
        sec = round(time.monotonic() - t0, 2)
        raw_items = resp.get("items", []) if isinstance(resp, dict) else []
        enriched = []
        for idx, item in enumerate(raw_items[:3], start=1):
            p = enrich_raw_llm_item(
                item,
                cat_slug="khan-cap",
                sub_slug="goi-119-110",
                seq=idx,
                model_name=model_name,
                slots_catalog=slots_catalog,
            )
            enriched.append(p)
        safety = audit_safety_and_disclaimers(enriched)
        return {
            "model": model_name,
            "status": "PASS" if len(enriched) == 3 and not safety else "WARN",
            "latency_sec": sec,
            "items_returned": len(raw_items),
            "items_enriched_valid": len(enriched),
            "safety_issues": safety,
            "samples": [
                {
                    "id": p.id,
                    "vi": p.vi,
                    "zh": p.zh,
                    "pinyin": p.pinyin,
                    "pinyinSpoken": p.pinyinSpoken,
                    "viRead": p.viRead,
                    "replies": [{"zh": r.zh, "pinyin": r.pinyin, "vi": r.vi} for r in p.replies],
                    "slots": p.slots,
                    "slotVariants_count": len(p.slotVariants),
                    "register": p.speech_register,
                    "urgency": p.urgency,
                }
                for p in enriched
            ],
        }
    except Exception as exc:
        return {
            "model": model_name,
            "status": "FAIL",
            "latency_sec": round(time.monotonic() - t0, 2),
            "error": f"{type(exc).__name__}: {exc}",
        }


def run_calibration(client: OpenAICompatibleClient, eval_model: str) -> dict[str, Any]:
    payload = [
        {
            "id": item["id"],
            "category": item["category"],
            "sub": item["sub"],
            "urgency": item["urgency"],
            "vi": item["vi"],
            "zh": item["zh"],
            "replies": item["replies"],
        }
        for item in CALIBRATION_12
    ]
    meta_by_id = {item["id"]: item for item in CALIBRATION_12}
    user_prompt = (
        f"Thẩm định khắt khe {len(payload)} câu sau và trả về JSON:\n"
        f"{json.dumps(payload, ensure_ascii=False)}"
    )
    t0 = time.monotonic()
    try:
        resp = client.chat_json(
            EVAL_SYSTEM_PROMPT,
            user_prompt,
            model_override=eval_model,
            temperature=0.1,
            reasoning_effort="low",
            bypass_cache=True,
        )
        sec = round(time.monotonic() - t0, 2)
        raw_scores = resp.get("scores", []) if isinstance(resp, dict) else []
        rows = []
        bad_leaked: list[dict[str, Any]] = []
        good_too_low: list[dict[str, Any]] = []

        for s in raw_scores:
            pid = str(s.get("id", ""))
            if pid not in meta_by_id:
                continue
            dims = {
                "taiwan_natural": float(s.get("taiwan_natural", 0)),
                "politeness_fit": float(s.get("politeness_fit", 0)),
                "vi_match": float(s.get("vi_match", 0)),
                "standalone_clarity": float(s.get("standalone_clarity", 0)),
            }
            avg = round(sum(dims.values()) / 4.0, 2)
            row = {
                "id": pid,
                "expected": meta_by_id[pid]["expected"],
                "defect": meta_by_id[pid]["defect"],
                **dims,
                "avg": avg,
                "reason": str(s.get("reason", "")).strip(),
            }
            rows.append(row)
            if row["expected"] == "bad" and avg >= 4.0:
                bad_leaked.append(row)
            if row["expected"] == "good" and avg < 4.0:
                good_too_low.append(row)

        passed = (len(rows) == 12) and (len(bad_leaked) == 0) and (len(good_too_low) == 0)
        return {
            "eval_model": eval_model,
            "status": "PASS" if passed else "FAIL_CALIBRATION",
            "latency_sec": sec,
            "scored_count": len(rows),
            "bad_sentences_scored_ge_4": bad_leaked,
            "good_sentences_scored_lt_4": good_too_low,
            "rows": rows,
        }
    except Exception as exc:
        return {
            "eval_model": eval_model,
            "status": "ERROR",
            "latency_sec": round(time.monotonic() - t0, 2),
            "error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    config = LLMConfig()
    config.timeout_sec = min(config.timeout_sec, 45.0)
    config.max_retries = min(config.max_retries, 2)
    logger.info(
        "Running Step 1 (gen=%s) and Step 2 (calibration eval=%s), delay=%ss",
        config.model,
        config.eval_model,
        config.request_delay_sec,
    )

    client = OpenAICompatibleClient(config)
    slots_catalog = load_slots_data()
    report: dict[str, Any] = {
        "configured_llm_model": config.model,
        "configured_eval_model": config.eval_model,
        "step1_generation": [],
        "step2_calibration": [],
    }

    # --- Step 1: Test LLM_MODEL (gemini-3.6-flash); fallback to gemini-2.5-flash only if 503/timeout ---
    g1 = test_generation_model(client, config.model, slots_catalog)
    report["step1_generation"].append(g1)
    print(f"[STEP 1] {config.model}: {g1['status']} ({g1['latency_sec']}s)")
    if g1["status"] == "FAIL":
        logger.warning("Primary %s failed; testing requested fallback gemini-2.5-flash...", config.model)
        g_fb = test_generation_model(client, "gemini-2.5-flash", slots_catalog)
        report["step1_generation"].append(g_fb)
        print(f"[STEP 1 FALLBACK] gemini-2.5-flash: {g_fb['status']} ({g_fb['latency_sec']}s)")

    # --- Step 2: Calibrate LLM_EVAL_MODEL (gemini-4-hydrogen) on 12 sentences ---
    c1 = run_calibration(client, config.eval_model)
    report["step2_calibration"].append(c1)
    print(
        f"[STEP 2] {config.eval_model}: {c1['status']} ({c1['latency_sec']}s), "
        f"bad_ge_4={len(c1.get('bad_sentences_scored_ge_4', []))}"
    )
    if c1["status"] != "PASS":
        for fb_eval in ("gemini-3.8-flash", "gemini-2.5-pro"):
            if fb_eval == config.eval_model:
                continue
            logger.warning("Calibration failed on %s; trying fallback evaluator %s...", config.eval_model, fb_eval)
            c_fb = run_calibration(client, fb_eval)
            report["step2_calibration"].append(c_fb)
            print(
                f"[STEP 2 FALLBACK] {fb_eval}: {c_fb['status']} ({c_fb['latency_sec']}s), "
                f"bad_ge_4={len(c_fb.get('bad_sentences_scored_ge_4', []))}"
            )
            if c_fb["status"] == "PASS":
                break

    report["usage"] = {
        "total_calls": client.budget.total_calls,
        "total_input_tokens": client.budget.total_input_tokens,
        "total_output_tokens": client.budget.total_output_tokens,
        "per_model": client.budget.per_model_usage,
    }
    Path("sources/calibration_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\nSaved sources/calibration_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
