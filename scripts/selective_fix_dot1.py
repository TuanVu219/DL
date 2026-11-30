"""Selective regeneration & definite fixes for Đợt 1 (data/pilot_khan_cap.json).

1. Archives the original v1 file to data/archive/pilot_khan_cap_v1.json (if not already archived).
2. Calls LLM_MODEL (gemini-3.6-flash) ONLY for:
   - Subcategory 1.7 (emg-007-001..006): regenerate valid {zh, vi} replies (retry up to 2x).
   - emg-006-001, emg-001-006, emg-004-006: regenerate natural Vietnamese `vi` with 0 CJK chars.
3. Applies definite deterministic fixes (掉掉了->掉了, 派出場/派駐所->派出所, remove 路易莎超商 reply,
   fix 'mượn mượn', align emg-001-004 vi with zh, unify 臺->台).
4. Adds zhAlternatives + 'cần người Đài chọn' for awkward/too-long phrases WITHOUT changing main zh.
5. Recomputes all deterministic fields (pinyin, pinyinSpoken, viRead, viReadWarn, slotVariants,
   replies[*].pinyin, entity/number flags) with numberOneReading='yao' and validates hard lint.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.number_reading import NumberOneReading
from scripts.pilot_generate import ALLOWED_EMERGENCY_NUMBERS, GEN_SYSTEM_PROMPT, _has_valid_replies
from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.schema import Phrase, PhraseDataset, PhraseDatasetMeta, ReplyItem, VIREAD_VERSION
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import (
    detect_unverified_entities,
    extract_numbers_3plus,
    has_cjk,
    lint_phrase_records,
    lint_taiwan_text,
    normalize_to_taiwan,
)
from scripts.viread_gen import generate_viread

load_dotenv()
logger = logging.getLogger(__name__)

SRC_PATH = Path("data/pilot_khan_cap.json")
ARCHIVE_PATH = Path("data/archive/pilot_khan_cap_v1.json")


def _regen_emg007_replies(
    client: OpenAICompatibleClient,
    phrases: list[dict[str, Any]],
    model_override: str | None = None,
) -> dict[str, list[dict[str, str]]]:
    targets = [p for p in phrases if p["id"].startswith("emg-007-")]
    prompt_items = [{"id": p["id"], "vi": p["vi"], "zh": p["zh"]} for p in targets]
    base_prompt = (
        "Sinh đúng 2 câu đáp lại (replies) tự nhiên của người Đài Loan cho mỗi câu khẩn cấp sau.\n"
        "YÊU CẦU CỨNG:\n"
        "- Trả về JSON dạng: {\"items\": [{\"id\": \"emg-007-001\", \"replies\": [{\"zh\": \"...\", \"vi\": \"...\"}, ...]}]}\n"
        "- Mỗi reply BẮT BUỘC là object có đúng 2 khóa chuỗi `zh` (phồn thể Đài Loan, dùng 台 không dùng 臺) và `vi` (tiếng Việt thuần, KHÔNG có bất kỳ chữ Hán nào).\n"
        "- KHÔNG tự bịa tên riêng, thương hiệu hay cơ quan cụ thể; chỉ dùng cách nói chung (便利商店, 警察, 醫院, 119, 110).\n"
        f"Danh sách câu:\n{json.dumps(prompt_items, ensure_ascii=False, indent=2)}"
    )

    result: dict[str, list[dict[str, str]]] = {}
    for attempt in range(3):
        cur_prompt = (
            base_prompt
            if attempt == 0
            else base_prompt + "\nSỬA LỖI: replies PHẢI là mảng object {\"zh\": ..., \"vi\": ...}, không trả chuỗi trần!"
        )
        resp = client.chat_json(
            GEN_SYSTEM_PROMPT,
            cur_prompt,
            model_override=model_override,
            temperature=0.25,
            bypass_cache=(attempt > 0),
        )
        items = resp.get("items", []) if isinstance(resp, dict) else []
        parsed: dict[str, list[dict[str, str]]] = {}
        ok_all = True
        for it in items:
            if not isinstance(it, dict) or not _has_valid_replies(it):
                ok_all = False
                continue
            pid = str(it.get("id", "")).strip()
            clean_reps = []
            for rep in it["replies"]:
                rzh = normalize_to_taiwan(str(rep["zh"]).strip())
                rvi = str(rep["vi"]).strip()
                if has_cjk(rvi) or any(v.severity == "error" for v in lint_taiwan_text(rzh)):
                    ok_all = False
                    continue
                clean_reps.append({"zh": rzh, "vi": rvi})
            if clean_reps:
                parsed[pid] = clean_reps
        if ok_all and all(p["id"] in parsed for p in targets):
            result = parsed
            break
        result.update(parsed)
    if not all(p["id"] in result for p in targets):
        missing = [p["id"] for p in targets if p["id"] not in result]
        raise RuntimeError(f"Failed to regenerate valid replies for: {missing}")
    return result


def _regen_vi_no_cjk(
    client: OpenAICompatibleClient,
    phrases: list[dict[str, Any]],
    model_override: str | None = None,
) -> dict[str, str]:
    target_ids = ("emg-006-001", "emg-001-006", "emg-004-006")
    targets = [p for p in phrases if p["id"] in target_ids]
    prompt_items = [{"id": p["id"], "zh": p["zh"], "old_vi": p["vi"]} for p in targets]
    prompt = (
        "Viết lại trường `vi` bằng tiếng Việt tự nhiên, ngắn gọn, chính xác nghĩa của `zh` cho 3 câu sau.\n"
        "YÊU CẦU CỨNG:\n"
        "- TUYỆT ĐỐI KHÔNG chứa bất kỳ ký tự chữ Hán (CJK) nào trong `vi`, kể cả trong ngoặc "
        "(ví dụ: viết 'thẻ cư trú (ARC)', 'thẻ bảo hiểm y tế (BHYT)', KHÔNG viết 居留證 hay 健保).\n"
        "- Trả về JSON dạng: {\"items\": [{\"id\": \"...\", \"vi\": \"...\"}]}\n"
        f"Danh sách:\n{json.dumps(prompt_items, ensure_ascii=False, indent=2)}"
    )
    for attempt in range(3):
        resp = client.chat_json(
            GEN_SYSTEM_PROMPT,
            prompt,
            model_override=model_override,
            temperature=0.2,
            bypass_cache=(attempt > 0),
        )
        items = resp.get("items", []) if isinstance(resp, dict) else []
        out: dict[str, str] = {}
        for it in items:
            if not isinstance(it, dict):
                continue
            pid = str(it.get("id", "")).strip()
            vi = str(it.get("vi", "")).strip()
            if pid in target_ids and vi and not has_cjk(vi):
                out[pid] = vi
        if len(out) == len(target_ids):
            return out
    raise RuntimeError("Failed to regenerate CJK-free vi for emg-006-001, emg-001-006, emg-004-006")


def _append_unique(lst: list[str], item: str) -> None:
    norm = normalize_to_taiwan(item.strip())
    if norm and norm not in lst:
        lst.append(norm)


def _refresh_phrase_deterministic(
    raw_p: dict[str, Any],
    slots_catalog: dict[str, list[dict]],
    extra_notes: list[str],
    number_one_reading: NumberOneReading = "yao",
) -> Phrase:
    pid = raw_p["id"]
    vi = str(raw_p["vi"]).strip()
    if has_cjk(vi):
        raise ValueError(f"{pid} still has CJK in vi: {vi!r}")
    zh = normalize_to_taiwan(str(raw_p["zh"]).strip())
    alts = [normalize_to_taiwan(str(a).strip()) for a in (raw_p.get("zhAlternatives") or []) if str(a).strip()]
    # Deduplicate alts preserving order
    alts = list(dict.fromkeys(alts))

    replies: list[ReplyItem] = []
    for rep in raw_p.get("replies") or []:
        rzh = normalize_to_taiwan(str(rep["zh"]).strip())
        rvi = str(rep["vi"]).strip()
        if has_cjk(rvi):
            raise ValueError(f"{pid} reply has CJK in vi: {rvi!r}")
        replies.append(
            ReplyItem(zh=rzh, pinyin=generate_pinyin(rzh, number_one_reading=number_one_reading), vi=rvi)
        )

    py = generate_pinyin(zh, number_one_reading=number_one_reading)
    py_spoken, _ = generate_spoken_pinyin(zh, number_one_reading=number_one_reading)
    viread, vr_warns = generate_viread(zh, number_one_reading=number_one_reading)

    detected_slots = list(dict.fromkeys(re.findall(r"\{([a-z0-9_]+)\}", zh)))
    slot_variants = (
        render_slot_variants(vi, zh, slots_catalog=slots_catalog, number_one_reading=number_one_reading)
        if detected_slots
        else []
    )

    # Rebuild structured reviewNotes cleanly
    notes_parts: list[str] = []

    # 1. Unverified proper nouns across zh, zhAlternatives, replies
    unverified_entities: list[str] = []
    for txt in [zh, *alts, *(r.zh for r in replies)]:
        for ent in detect_unverified_entities(txt):
            if ent not in unverified_entities:
                unverified_entities.append(ent)
    if unverified_entities:
        notes_parts.append(f"tên riêng chưa xác minh ({', '.join(unverified_entities)})")

    # 2. Tier-2 vocab warnings
    t2_warns = [
        v for v in lint_taiwan_text(zh, field="zh", phrase_id=pid)
        if v.severity == "warning" and v.rule != "unverified_entity"
    ]
    if t2_warns:
        notes_parts.append("Lint cảnh báo (Tầng 2): " + "; ".join(f"{w.found}->{w.suggestion}" for w in t2_warns))

    # 3. Numbers >=3 digits
    matched_nums = (
        extract_numbers_3plus(zh)
        + extract_numbers_3plus(vi)
        + [n for r in replies for n in (extract_numbers_3plus(r.zh) + extract_numbers_3plus(r.vi))]
    )
    allowed_hits = sorted({n for n in matched_nums if n in ALLOWED_EMERGENCY_NUMBERS})
    if allowed_hits:
        notes_parts.append(f"cần xác minh nguồn (Giai đoạn E: {', '.join(allowed_hits)})")
        notes_parts.append(f"cần người Đài xác nhận cách đọc số ({', '.join(allowed_hits)})")

    # 4. 3rd-tone chains & polyphones
    if any("chuỗi ≥3 thanh 3" in w for w in vr_warns):
        notes_parts.append("Cần duyệt nhịp biến điệu chuỗi ≥3 thanh 3")
    if any("đa âm - cần người xác nhận" in w for w in vr_warns):
        notes_parts.append(next(w for w in vr_warns if "đa âm - cần người xác nhận" in w))

    # 5. Extra editorial notes (e.g., "cần người Đài chọn", Phase E agency placeholder)
    for note in extra_notes:
        if note and note not in notes_parts:
            notes_parts.append(note)

    # 6. Preserve original [FLAG eval=...] if not resolved by definite fix
    orig_notes = str(raw_p.get("reviewNotes") or "")
    for seg in [s.strip() for s in orig_notes.split("|") if s.strip()]:
        if seg.startswith("[FLAG") or seg.startswith("[eval="):
            if seg not in notes_parts:
                notes_parts.append(seg)

    return Phrase(
        id=pid,
        category=raw_p["category"],
        sub=raw_p["sub"],
        vi=vi,
        zh=zh,
        zhAlternatives=alts,
        pinyin=py,
        pinyinSpoken=py_spoken,
        viRead=viread,
        viReadWarn=vr_warns,
        replies=replies,
        tags=raw_p.get("tags") or [],
        slots=detected_slots,
        slotVariants=slot_variants,
        register=raw_p.get("register", "urgent"),
        urgency=raw_p.get("urgency", "emergency"),
        disclaimer=raw_p.get("disclaimer"),
        source=raw_p["source"],
        qualityFlag=raw_p.get("qualityFlag", "ok"),
        evalScore=raw_p.get("evalScore"),
        reviewed=False,
        reviewedBy=None,
        reviewedAt=None,
        reviewNotes=" | ".join(notes_parts),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=None, help="Optional model override (e.g. gemini-2.5-flash on 503).")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    if not SRC_PATH.exists():
        raise FileNotFoundError(f"Missing {SRC_PATH}")

    ARCHIVE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE_PATH.exists():
        shutil.copy2(SRC_PATH, ARCHIVE_PATH)
        logger.info("Archived v1 dataset to %s", ARCHIVE_PATH)
    else:
        logger.info("Archive already exists at %s — keeping untouched", ARCHIVE_PATH)

    raw_data = json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))
    phrases: list[dict[str, Any]] = raw_data["phrases"]

    config = LLMConfig()
    client = OpenAICompatibleClient(config)
    used_model = args.model or config.model

    logger.info("1) Regenerating valid {zh, vi} replies for subcategory 1.7 (emg-007-001..006) using %s...", used_model)
    new_007_replies = _regen_emg007_replies(client, phrases, model_override=args.model)

    logger.info("2) Regenerating CJK-free vi for emg-006-001, emg-001-006, emg-004-006 using %s...", used_model)
    new_vi_map = _regen_vi_no_cjk(client, phrases, model_override=args.model)

    extra_notes_by_id: dict[str, list[str]] = {}
    resolved_flag_ids = {"emg-006-001", "emg-004-004", "emg-001-004", "emg-001-005"}

    for p in phrases:
        pid = p["id"]
        extra_notes_by_id[pid] = []

        # Apply selective LLM regens
        if pid in new_007_replies:
            p["replies"] = new_007_replies[pid]
            extra_notes_by_id[pid].append("đã sinh lại replies chuẩn {zh, vi}")

        if pid in new_vi_map:
            p["vi"] = new_vi_map[pid]
            extra_notes_by_id[pid].append("đã sinh lại vi không chứa chữ Hán")

        # Definite deterministic fixes
        if pid == "emg-004-004":
            p["zh"] = p["zh"].replace("掉掉了", "掉了")
            extra_notes_by_id[pid].append("đã sửa 掉掉了→掉了")

        if pid == "emg-001-006":
            p["zhAlternatives"] = [a.replace("派出場", "派出所") for a in p.get("zhAlternatives", [])]
            extra_notes_by_id[pid].append("đã sửa 派出場→派出所 trong zhAlternatives")

        if pid == "emg-004-003":
            p["zhAlternatives"] = [a.replace("派駐所", "派出所") for a in p.get("zhAlternatives", [])]
            extra_notes_by_id[pid].append("đã sửa 派駐所→派出所 trong zhAlternatives")

        if pid == "emg-001-005":
            p["replies"] = [r for r in p.get("replies", []) if "路易莎" not in r.get("zh", "")]
            extra_notes_by_id[pid].append("đã xóa reply 路易莎超商")

        if pid == "emg-003-003":
            p["vi"] = p["vi"].replace("mượn mượn", "mượn")
            extra_notes_by_id[pid].append("đã sửa lỗi lặp từ 'mượn mượn'")

        if pid == "emg-001-004":
            p["vi"] = "Có người bị ngất xỉu, mau gọi xe cấp cứu 119!"
            extra_notes_by_id[pid].append("đã sửa vi khớp zh (bỏ 'bị hất văng')")

        # Clear old resolved eval FLAG strings (keep a clean audit note instead)
        if pid in resolved_flag_ids:
            p["reviewNotes"] = ""

        # Awkward phrases: DO NOT change main zh; add alternatives + 'cần người Đài chọn'
        if pid == "emg-002-001":
            _append_unique(p["zhAlternatives"], "我出車禍了，我的{body_part}受重傷，請幫我叫119！")
            extra_notes_by_id[pid].append("cần người Đài chọn")

        if pid == "emg-001-003":
            _append_unique(p["zhAlternatives"], "這裡有人偷東西，請幫我報警！")
            _append_unique(p["zhAlternatives"], "我的東西被偷了，請幫我報警！")
            extra_notes_by_id[pid].append("cần người Đài chọn")

        if pid == "emg-001-002":
            _append_unique(p["zhAlternatives"], "我在{place}，這裡發生了嚴重車禍！")
            extra_notes_by_id[pid].append("cần người Đài chọn")

        if pid == "emg-002-002":
            _append_unique(p["zhAlternatives"], "有人{body_part}受傷，流了很多血！")
            extra_notes_by_id[pid].append("cần người Đài chọn")

        # Too-long phrases: propose shorter alternatives in zhAlternatives; agency name left blank for Phase E
        if pid == "emg-008-004":
            _append_unique(p["zhAlternatives"], "我現在不安全，可以暫時在這裡躲一下嗎？")
            _append_unique(p["zhAlternatives"], "我沒有地方去，可以在這裡躲一下嗎？")
            extra_notes_by_id[pid].append("cần người Đài chọn (bản ngắn hơn)")

        if pid == "emg-003-004":
            _append_unique(p["zhAlternatives"], "我迷路了，手機沒電，請問公車站怎麼走？")
            extra_notes_by_id[pid].append("cần người Đài chọn (bản ngắn hơn)")

        if pid == "emg-008-001":
            _append_unique(p["zhAlternatives"], "我現在有危險，請幫我聯絡＿＿＿！")
            extra_notes_by_id[pid].append(
                "tên văn phòng đại diện để trống chờ Giai đoạn E | cần người Đài chọn (bản ngắn hơn)"
            )

        if pid == "emg-008-005":
            _append_unique(p["zhAlternatives"], "請借我電話，我要打給＿＿＿！")
            extra_notes_by_id[pid].append("tên văn phòng đại diện để trống chờ Giai đoạn E")

    slots_catalog = load_slots_data()
    rebuilt: list[Phrase] = [
        _refresh_phrase_deterministic(p, slots_catalog, extra_notes_by_id[p["id"]], number_one_reading="yao")
        for p in phrases
    ]

    # Mandatory hard lint on the entire refreshed dataset
    phrase_dicts = [p.model_dump(by_alias=True) for p in rebuilt]
    errors, warnings = lint_phrase_records(phrase_dicts, fail_on_error=True)

    dataset = PhraseDataset(
        meta=PhraseDatasetMeta(
            viReadVersion=VIREAD_VERSION,
            numberOneReading="yao",
            seed=raw_data["meta"].get("seed", 42),
            generatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            phase="B-pilot-khan-cap-v1.1-selective-fix",
        ),
        phrases=rebuilt,
    )
    SRC_PATH.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    summary = {
        "archived_to": ARCHIVE_PATH.as_posix(),
        "updated_file": SRC_PATH.as_posix(),
        "total_phrases": len(rebuilt),
        "all_reviewed_false": all(p.reviewed is False for p in rebuilt),
        "tier1_errors": len(errors),
        "tier2_warnings": len(warnings),
        "unverified_entity_warnings": [
            {"id": w.phrase_id, "field": w.field, "found": w.found}
            for w in warnings
            if w.rule == "unverified_entity"
        ],
        "regenerated_007_replies_counts": {k: len(v) for k, v in new_007_replies.items()},
        "regenerated_vi": new_vi_map,
        "llm_calls": client.budget.total_calls,
        "cache_hits": client.budget.cache_hits,
    }
    Path("sources/pilot_khan_cap_selective_fix_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
