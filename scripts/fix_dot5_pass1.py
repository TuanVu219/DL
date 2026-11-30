"""Apply Pass-1 patches to Đợt 5 (data/pilot_dot5.json), archiving the original in data/archive/."""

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

DOT5_PATH = Path("data/pilot_dot5.json")
ARCHIVE_PATH = Path("data/archive/pilot_dot5_before_pass1.json")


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
        shutil.copy2(DOT5_PATH, ARCHIVE_PATH)

    data = json.loads(DOT5_PATH.read_text(encoding="utf-8"))
    slots_catalog = load_slots_data()
    changed_ids: list[str] = []

    for p in data["phrases"]:
        pid = p["id"]
        orig_snapshot = json.dumps(p, ensure_ascii=False, sort_keys=True)

        if pid == "cvs-003-006":
            p["zh"] = p["zh"].replace("程式碼", "代碼")
            alts = [a.replace("程式碼", "代碼") for a in (p.get("zhAlternatives") or [])]
            if "我有取件編號，請問怎麼操作？" not in alts:
                alts.append("我有取件編號，請問怎麼操作？")
            p["zhAlternatives"] = alts
            for rep in p.get("replies") or []:
                rep["zh"] = rep["zh"].replace("程式碼", "代碼")
            _append_note(p, "Pass1 sửa: OpenCC 列印程式碼->列印代碼, thêm 取件編號 vào zhAlternatives")

        elif pid == "cvs-001-003":
            p["vi"] = "Cho tôi lưu hóa đơn điện tử (quét mã vạch)."
            alts = list(p.get("zhAlternatives") or [])
            for cand in ("發票存載具，謝謝。", "我要刷載具，謝謝。"):
                if cand not in alts:
                    alts.append(cand)
            p["zhAlternatives"] = alts
            if len(p.get("replies") or []) >= 2:
                p["replies"][0]["vi"] = "Xin vui lòng quét mã vạch lưu hóa đơn."
                p["replies"][1]["vi"] = "Được rồi, đã lưu hóa đơn điện tử."
            _append_note(p, "Pass1 sửa vi 載具 | cần người Đài chọn (載具存裡面 vs 發票存載具 / 我要刷載具)")

        elif pid == "cvs-005-002":
            for rep in p.get("replies") or []:
                if "Vợ vâng" in rep["vi"]:
                    rep["vi"] = "Vâng, bạn tự lấy ở đây nhé."
            _append_note(p, "Pass1 sửa lỗi gõ reply 'Vợ vâng' -> 'Vâng, bạn tự lấy ở đây nhé.'")

        elif pid == "cvs-002-002":
            for rep in p.get("replies") or []:
                if "Vợ vâng" in rep["vi"]:
                    rep["vi"] = "Vâng, xin vui lòng đợi một lát."
            _append_note(p, "Pass1 sửa lỗi gõ reply 'Vợ vâng' -> 'Vâng, xin vui lòng đợi một lát.'")

        elif pid == "cvs-002-005":
            alts = list(p.get("zhAlternatives") or [])
            if "請問要怎麼寄包裹？" not in alts:
                alts.append("請問要怎麼寄包裹？")
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (請問寄包裹要怎麼辦理 vs 請問要怎麼寄包裹)")

        elif pid in ("stu-002-001", "stu-002-004"):
            p["vi"] = p["vi"].replace("Thầy ơi", "Thầy/Cô ơi")
            _append_note(p, "Pass1 sửa: 'Thầy ơi' -> 'Thầy/Cô ơi'")

        elif pid == "stu-004-002":
            for rep in p.get("replies") or []:
                rep["zh"] = rep["zh"].replace("標19的電話", "標示的電話")
            _append_note(p, "Pass1 sửa lỗi gõ reply '標19的電話' -> '標示的電話'")

        elif pid == "stu-005-003":
            for rep in p.get("replies") or []:
                rep["zh"] = rep["zh"].replace("報名錶", "報名表")
            _append_note(p, "Pass1 sửa lỗi chữ đồng âm reply '報名錶' -> '報名表'")

        if json.dumps(p, ensure_ascii=False, sort_keys=True) != orig_snapshot:
            _recompute_derived(p, slots_catalog)
            changed_ids.append(pid)

    all_records = []
    for fn in (
        "data/pilot_khan_cap.json",
        "data/pilot_kham_benh.json",
        "data/pilot_dot3.json",
        "data/pilot_dot4.json",
    ):
        all_records.extend(json.loads(Path(fn).read_text(encoding="utf-8"))["phrases"])
    all_records.extend(data["phrases"])
    errs, warns = lint_phrase_records(all_records, fail_on_error=True)

    data["meta"]["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    DOT5_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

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
