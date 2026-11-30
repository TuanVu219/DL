"""Resume & finish Đợt 2 (kham-benh) cleanly without re-calling the 9 cached subcategories.

1. Loads existing 42 phrases from data/pilot_kham_benh.json (sets generatorModel='gemini-3.6-flash').
2. Fixes med-003-003 Thai-script typo in vi -> 'Bác sĩ ơi, {body_part} của tôi bị sưng lên.'
3. Adds naturalness alternatives (zhAlternatives + 'cần người Đài chọn', NOT changing main zh) for:
   - med-001-004 -> '這是我的健保卡。'
   - med-001-005 -> '請問輪到我了嗎？'
   - med-002-001, med-002-003 -> mark 'cần người Đài chọn'
4. Generates ONLY the 2 remaining subcategories:
   - kham-benh/giay-kham-nhap-vien-thanh-toan (3 phrases)
   - kham-benh/suc-khoe-tinh-than (5 help-seeking phrases: urgency='high', reviewed=False, routing=['119', '1925'])
   Tries config.model (gemini-3.6-flash) first; on 429 daily quota falls back to gemini-3.8-flash and
   records exact generatorModel per phrase.
5. Re-renders ALL {slot} variants (including 105 combinations for 2-slot {body_part}+{duration}) with
   updated data/slots.json.
6. Runs independent LLM evaluation (gemini-4-hydrogen) on all 50 medical phrases, enforces reviewed=False,
   runs full Tier-1 lint, exports review/review_batch_02.csv (with 2.11 & flagged at top), and writes
   sources/pilot_kham_benh_report.json.
"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from scripts.export_review_csv import export_review_batches
from scripts.llm_client import LLMConfig, OpenAICompatibleClient, QuotaExhaustedError
from scripts.pilot_eval import evaluate_dataset_with_llm
from scripts.pilot_generate import (
    GEN_SYSTEM_PROMPT,
    _has_valid_replies,
    _norm_key,
    _validate_emergency_constraints,
    build_generation_prompt,
    enrich_raw_llm_item,
)
from scripts.pinyin_gen import detect_polyphone_watchlist, generate_pinyin, generate_spoken_pinyin
from scripts.run_pilot_100 import select_report_samples, summarize_score_distribution
from scripts.schema import Phrase, PhraseDataset, PhraseDatasetMeta, VIREAD_VERSION
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import TaiwanLintError, lint_phrase_records
from scripts.viread_gen import generate_viread

load_dotenv()
logger = logging.getLogger(__name__)

OUT_JSON = Path("data/pilot_kham_benh.json")
REMAINING_PLAN: list[tuple[str, str, int, list[str]]] = [
    ("kham-benh", "giay-kham-nhap-vien-thanh-toan", 3, []),
    ("kham-benh", "suc-khoe-tinh-than", 5, []),
]


def _append_unique(lst: list[str], item: str) -> None:
    if item not in lst:
        lst.append(item)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    raw_data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    slots_catalog = load_slots_data()

    existing_phrases: list[Phrase] = []
    seen_zh: set[str] = set()
    seen_vi: set[str] = set()
    existing_zh_list: list[str] = []

    for raw_p in raw_data["phrases"]:
        pid = raw_p["id"]
        if pid == "med-003-003":
            raw_p["vi"] = "Bác sĩ ơi, {body_part} của tôi bị sưng lên."
            notes = str(raw_p.get("reviewNotes") or "")
            fix_note = "đã sửa lỗi lọt chữ Thái trong vi"
            if fix_note not in notes:
                raw_p["reviewNotes"] = f"{notes} | {fix_note}".strip(" |")

        if pid == "med-001-004":
            _append_unique(raw_p["zhAlternatives"], "這是我的健保卡。")
            if "cần người Đài chọn" not in str(raw_p.get("reviewNotes") or ""):
                raw_p["reviewNotes"] = f"{raw_p.get('reviewNotes', '')} | cần người Đài chọn".strip(" |")

        if pid == "med-001-005":
            _append_unique(raw_p["zhAlternatives"], "請問輪到我了嗎？")
            if "cần người Đài chọn" not in str(raw_p.get("reviewNotes") or ""):
                raw_p["reviewNotes"] = f"{raw_p.get('reviewNotes', '')} | cần người Đài chọn".strip(" |")

        if pid in ("med-002-001", "med-002-003"):
            if "cần người Đài chọn" not in str(raw_p.get("reviewNotes") or ""):
                raw_p["reviewNotes"] = f"{raw_p.get('reviewNotes', '')} | cần người Đài chọn".strip(" |")

        # Re-render slots with updated 7-item duration catalog (105 combos for 2-slot phrases)
        zh = raw_p["zh"]
        vi = raw_p["vi"]
        detected_slots = list(dict.fromkeys(re.findall(r"\{([a-z0-9_]+)\}", zh)))
        raw_p["slots"] = detected_slots
        raw_p["slotVariants"] = (
            render_slot_variants(vi, zh, slots_catalog=slots_catalog, number_one_reading="yao")
            if detected_slots
            else []
        )
        raw_p["pinyin"] = generate_pinyin(zh, number_one_reading="yao")
        raw_p["pinyinSpoken"], _ = generate_spoken_pinyin(zh, number_one_reading="yao")
        raw_p["viRead"], raw_p["viReadWarn"] = generate_viread(zh, number_one_reading="yao")
        raw_p["generatorModel"] = raw_p.get("generatorModel") or raw_p.get("source", {}).get("author") or "gemini-3.6-flash"
        raw_p["reviewed"] = False
        raw_p["reviewedBy"] = None
        raw_p["reviewedAt"] = None

        p = Phrase.model_validate(raw_p)
        existing_phrases.append(p)
        seen_zh.add(_norm_key(p.zh))
        seen_vi.add(_norm_key(p.vi))
        existing_zh_list.append(p.zh)

    # Check if the 2 remaining subcategories already exist (idempotent resume)
    existing_subs = {p.sub for p in existing_phrases}
    config = LLMConfig()
    # Use a tighter retry count (2) during fallback probing so 503/429 models fail over quickly
    probe_config = LLMConfig()
    probe_config.max_retries_on_429 = 2
    client = OpenAICompatibleClient(probe_config)
    rejected_log: list[dict[str, str]] = []
    # gemini-3.6-flash (429 daily quota), gemini-3.8-flash (503), gemini-3.7-flash (503) are unavailable;
    # fall back directly to gemini-4-hydrogen for the final 2 subcategories, recording exact generatorModel per phrase.
    fallback_models = ["gemini-4-hydrogen"]
    active_gen_model = "gemini-4-hydrogen"

    for cat_slug, sub_slug, target_n, allowed_slots in REMAINING_PLAN:
        if sub_slug in existing_subs:
            logger.info("Subcategory %s/%s already present — skipping generation.", cat_slug, sub_slug)
            continue

        logger.info("Generating %d phrases for %s/%s using %s...", target_n, cat_slug, sub_slug, active_gen_model)
        prompt = build_generation_prompt(cat_slug, sub_slug, target_n, allowed_slots, existing_zh_list)
        resp: dict[str, Any] = {}
        used_model = active_gen_model

        models_to_try = [active_gen_model] + [m for m in fallback_models if m != active_gen_model]
        for cand_model in models_to_try:
            try:
                for attempt in range(3):
                    cur_prompt = (
                        prompt
                        if attempt == 0
                        else prompt
                        + "\n\nLƯU Ý SỬA LỖI SCHEMA: Trường `replies` BẮT BUỘC là mảng object "
                        '[{"zh": "...", "vi": "..."}], KHÔNG trả chuỗi trần và KHÔNG để chữ ngoài Latin/Việt trong `vi`.'
                    )
                    resp = client.chat_json(
                        GEN_SYSTEM_PROMPT,
                        cur_prompt,
                        model_override=cand_model,
                        temperature=0.3,
                        bypass_cache=(attempt > 0),
                    )
                    cand_items = resp.get("items", []) if isinstance(resp, dict) else []
                    if cand_items and all(_has_valid_replies(it) for it in cand_items if isinstance(it, dict)):
                        break
                used_model = cand_model
                active_gen_model = cand_model
                break
            except (QuotaExhaustedError, Exception) as exc:
                logger.warning("Model %s failed for %s/%s (%s) — trying next fallback if available...", cand_model, cat_slug, sub_slug, exc)
                resp = {}

        if not resp:
            raise RuntimeError(f"All generation models failed for {cat_slug}/{sub_slug}")

        items = resp.get("items", []) if isinstance(resp, dict) else []
        seq = 0
        for raw_item in items:
            if seq >= target_n:
                break
            if not isinstance(raw_item, dict):
                continue
            raw_vi = str(raw_item.get("vi", "")).strip()
            raw_zh = str(raw_item.get("zh", "")).strip()
            if not _norm_key(raw_zh) or not _norm_key(raw_vi):
                continue
            if _norm_key(raw_zh) in seen_zh or _norm_key(raw_vi) in seen_vi:
                continue
            if not _has_valid_replies(raw_item):
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": "malformed_replies", "vi": raw_vi, "zh": raw_zh})
                continue
            err = _validate_emergency_constraints(cat_slug, raw_vi, raw_zh)
            if err:
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": err, "vi": raw_vi, "zh": raw_zh})
                continue
            try:
                phrase = enrich_raw_llm_item(
                    raw_item,
                    cat_slug=cat_slug,
                    sub_slug=sub_slug,
                    seq=seq + 1,
                    model_name=used_model,
                    slots_catalog=slots_catalog,
                    number_one_reading="yao",
                )
            except (TaiwanLintError, KeyError, ValueError) as exc:
                rejected_log.append({"sub": f"{cat_slug}/{sub_slug}", "reason": f"{type(exc).__name__}:{exc}", "vi": raw_vi, "zh": raw_zh})
                continue
            seq += 1
            seen_zh.add(_norm_key(phrase.zh))
            seen_vi.add(_norm_key(phrase.vi))
            existing_zh_list.append(phrase.zh)
            existing_phrases.append(phrase)

    # Full Tier-1 lint BEFORE eval
    phrase_dicts = [p.model_dump(by_alias=True) for p in existing_phrases]
    lint_phrase_records(phrase_dicts, fail_on_error=True)

    dataset = PhraseDataset(
        meta=PhraseDatasetMeta(
            viReadVersion=VIREAD_VERSION,
            numberOneReading="yao",
            seed=raw_data["meta"].get("seed", 42),
            generatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            phase="B-pilot-kham-benh-complete",
        ),
        phrases=existing_phrases,
    )

    # Independent evaluation on ALL 50 phrases using gemini-4-hydrogen (use standard retry config for eval)
    eval_client = OpenAICompatibleClient(config)
    eval_summary = evaluate_dataset_with_llm(dataset, eval_client, batch_size=10)

    # Enforce reviewed=False on all 50 phrases & note if any phrase shared generator & eval model
    for p in dataset.phrases:
        p.reviewed = False
        p.reviewedBy = None
        p.reviewedAt = None
        if p.generatorModel == config.eval_model and "cùng model sinh/thẩm định" not in p.reviewNotes:
            p.reviewNotes = f"{p.reviewNotes} | lưu ý: sinh bằng {p.generatorModel} (cùng model thẩm định, cần người Đài duyệt)".strip(" |")

    OUT_JSON.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    csv_files = export_review_batches(OUT_JSON, review_dir=Path("review"), batch_size=100, start_batch_num=2)

    final_dicts = [p.model_dump(by_alias=True) for p in dataset.phrases]
    polyphone_counts: Counter[str] = Counter()
    gen_model_counts: Counter[str] = Counter()
    for p in final_dicts:
        gen_model_counts[str(p.get("generatorModel") or "unknown")] += 1
        for ch in detect_polyphone_watchlist(p["zh"]):
            polyphone_counts[ch] += 1

    report = {
        "category": "kham-benh",
        "output_json": OUT_JSON.as_posix(),
        "review_csv_files": [p.as_posix() for p in csv_files],
        "total_phrases_kept": len(final_dicts),
        "all_reviewed_false": all(p["reviewed"] is False for p in final_dicts),
        "generator_models_used": dict(gen_model_counts),
        "total_rejected": len(rejected_log),
        "rejected_log": rejected_log,
        "score_distribution": summarize_score_distribution(final_dicts),
        "eval_summary": eval_summary,
        "polyphones_encountered": dict(polyphone_counts.most_common()),
        "phrases_with_polyphones": sum(
            1 for p in final_dicts if any("đa âm - cần người xác nhận" in w for w in (p.get("viReadWarn") or []))
        ),
        "phrases_with_slots": sum(1 for p in final_dicts if p.get("slots")),
        "mental_health_count": sum(1 for p in final_dicts if p["sub"] == "suc-khoe-tinh-than"),
        "samples": select_report_samples(final_dicts, limit=15),
    }
    Path("sources/pilot_kham_benh_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k not in ("samples", "rejected_log")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
