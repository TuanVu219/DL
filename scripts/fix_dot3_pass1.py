"""Apply deterministic Pass-1 fixes for Đợt 3 (giao-thong + an-uong), archiving originals in data/archive/."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import lint_phrase_records
from scripts.viread_gen import generate_viread

DOT3_PATH = Path("data/pilot_dot3.json")
ARCHIVE_PATH = Path("data/archive/pilot_dot3_before_pass1.json")

_CJK_SPACE_RE = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")
_SLOT_SPACE_BEFORE_RE = re.compile(r"\s+(\{[a-z0-9_]+\})")
_SLOT_SPACE_AFTER_RE = re.compile(r"(\{[a-z0-9_]+\})\s+")


def _clean_zh_spacing(s: str) -> str:
    s = _CJK_SPACE_RE.sub("", s)
    s = _SLOT_SPACE_BEFORE_RE.sub(r"\1", s)
    s = _SLOT_SPACE_AFTER_RE.sub(r"\1", s)
    return s


def _append_note(p: dict, note: str) -> None:
    cur = str(p.get("reviewNotes") or "").strip()
    if note not in cur:
        p["reviewNotes"] = f"{cur} | {note}" if cur else note


def _recompute_derived(p: dict, slots_catalog: dict) -> None:
    zh = p["zh"]
    p["pinyin"] = generate_pinyin(zh, number_one_reading="yao")
    p["pinyinSpoken"], _ = generate_spoken_pinyin(zh, number_one_reading="yao")
    p["viRead"], p["viReadWarn"] = generate_viread(zh, number_one_reading="yao")
    for rep in p.get("replies") or []:
        rep["pinyin"] = generate_pinyin(rep["zh"], number_one_reading="yao")
    slots = list(dict.fromkeys(re.findall(r"\{([a-z0-9_]+)\}", zh)))
    p["slots"] = slots
    p["slotVariants"] = (
        render_slot_variants(p["vi"], zh, slots_catalog=slots_catalog, number_one_reading="yao")
        if slots
        else []
    )


def main() -> int:
    ARCHIVE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE_PATH.exists():
        shutil.copy2(DOT3_PATH, ARCHIVE_PATH)

    data = json.loads(DOT3_PATH.read_text(encoding="utf-8"))
    slots_catalog = load_slots_data()
    changed_ids: list[str] = []

    for p in data["phrases"]:
        pid = p["id"]
        orig_snapshot = json.dumps(p, ensure_ascii=False, sort_keys=True)

        # 1. Global spacing cleanup on zh, zhAlternatives, replies[*].zh for all Đợt 3 phrases
        p["zh"] = _clean_zh_spacing(p["zh"])
        p["zhAlternatives"] = [_clean_zh_spacing(a) for a in (p.get("zhAlternatives") or [])]
        for rep in p.get("replies") or []:
            rep["zh"] = _clean_zh_spacing(rep["zh"])

        # 2. Specific phrase fixes
        if pid == "fod-001-002":
            p["zh"] = "不好意思，可以給我菜單嗎？"
            p["replies"] = [
                {"zh": "好的，請看菜單。", "pinyin": "", "vi": "Vâng, xin mời xem menu."},
                {"zh": "我們有紙本菜單。", "pinyin": "", "vi": "Chúng tôi có menu giấy."},
            ]
            _append_note(p, "Pass1 sửa: 選單->菜單, 紙 選單->紙本菜單, sửa dịch reply 'Vợ ơi'->'Vâng'")

        elif pid == "trn-007-002":
            p["zh"] = "不好意思，我把東西忘在車上了。"
            p["zhAlternatives"] = [
                "不好意思，我把東西遺落在車上了。",
                "不好意思，我的東西掉在車上了。",
            ]
            _append_note(p, "Pass1 sửa: lỗi ký tự 'g落'->'忘在車上了', chuyển 遺落在車上了 vào zhAlternatives")

        elif pid == "trn-007-006":
            p["zh"] = "不好意思，我剛剛把皮夾掉在車上了。"
            p["zhAlternatives"] = ["不好意思，我剛剛把皮夾遺落在車上了。"]
            _append_note(p, "Pass1 sửa: lỗi ký tự '皮夾g在'->'皮夾掉在車上了', chuyển 遺落在車上了 vào zhAlternatives")

        elif pid == "fod-004-002":
            p["vi"] = "Xin lỗi, món {food} này bên trong có những gì vậy?"
            p["zh"] = "不好意思，請問這道{food}裡面有什麼？"
            p["zhAlternatives"] = ["不好意思，請問這道{food}是什麼味道？"]
            p["replies"] = [
                {"zh": "這是我們店裡的招牌特色菜。", "pinyin": "", "vi": "Đây là món đặc trưng của quán chúng tôi."},
                {"zh": "我幫您介紹一下裡面的食材。", "pinyin": "", "vi": "Tôi giới thiệu qua nguyên liệu bên trong cho bạn nhé."},
            ]
            _append_note(p, "Pass1 sửa: bỏ khoảng trắng quanh {food}, viết lại câu hỏi tự nhiên, sửa lỗi '特is色菜' trong reply")

        elif pid == "fod-006-001":
            for rep in p.get("replies") or []:
                rep["zh"] = re.sub(r"[，,]{2,}", "，", rep["zh"])
            _append_note(p, "Pass1 sửa: xóa dấu phẩy lặp '，,' trong replies")

        elif pid == "trn-002-001":
            alts = list(p.get("zhAlternatives") or [])
            for cand in ("請問這班公車有到{place}嗎？", "請問這台公車有到{place}嗎？"):
                if cand not in alts:
                    alts.append(cand)
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (這輛公車 vs 這班公車 / 這台公車)")

        elif pid == "trn-003-001":
            alts = list(p.get("zhAlternatives") or [])
            for cand in ("請問租腳踏車的地方在哪裡？", "請問YouBike站在哪裡？"):
                if cand not in alts:
                    alts.append(cand)
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (借車的地方 vs 租腳踏車的地方 / YouBike站)")

        # Recompute derived fields if anything changed
        if json.dumps(p, ensure_ascii=False, sort_keys=True) != orig_snapshot:
            _recompute_derived(p, slots_catalog)
            changed_ids.append(pid)

    # Verify 0 Tier-1 errors across ALL 3 pilot datasets
    all_records = []
    for fn in ("data/pilot_khan_cap.json", "data/pilot_kham_benh.json"):
        all_records.extend(json.loads(Path(fn).read_text(encoding="utf-8"))["phrases"])
    all_records.extend(data["phrases"])
    errs, warns = lint_phrase_records(all_records, fail_on_error=True)

    data["meta"]["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    DOT3_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "archived_to": ARCHIVE_PATH.as_posix(),
                "changed_count": len(changed_ids),
                "changed_ids": changed_ids,
                "total_records_checked": len(all_records),
                "tier1_errors": len(errs),
                "tier2_warnings": len(warns),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
