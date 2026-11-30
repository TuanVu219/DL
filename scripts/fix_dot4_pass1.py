"""Apply Pass-1 patches to Đợt 4 (data/pilot_dot4.json), archiving the original in data/archive/."""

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

DOT4_PATH = Path("data/pilot_dot4.json")
ARCHIVE_PATH = Path("data/archive/pilot_dot4_before_pass1.json")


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
        shutil.copy2(DOT4_PATH, ARCHIVE_PATH)

    data = json.loads(DOT4_PATH.read_text(encoding="utf-8"))
    slots_catalog = load_slots_data()
    changed_ids: list[str] = []

    for p in data["phrases"]:
        pid = p["id"]
        orig_snapshot = json.dumps(p, ensure_ascii=False, sort_keys=True)

        # 1. Fix OpenCC 社區 -> 社群 over-conversion across zh, zhAlternatives, replies
        if "社群" in p["zh"]:
            p["zh"] = p["zh"].replace("社群", "社區")
            _append_note(p, "Pass1 sửa: OpenCC 社群->社區")
        p["zhAlternatives"] = [a.replace("社群", "社區") for a in (p.get("zhAlternatives") or [])]
        for rep in p.get("replies") or []:
            if "社群" in rep["zh"]:
                rep["zh"] = rep["zh"].replace("社群", "社區")
                _append_note(p, "Pass1 sửa: OpenCC reply 社群->社區")

        # 2. Move hou-004-002 (garbage truck schedule) from bao-hu-hong -> hang-xom-rac-phan-loai
        if pid == "hou-004-002":
            p["sub"] = "hang-xom-rac-phan-loai"
            _append_note(p, "Pass1 sửa: chuyển nhóm con bao-hu-hong -> hang-xom-rac-phan-loai")

        # 3. Add zhAlternatives (keep main zh unchanged, mark 'cần người Đài chọn')
        elif pid == "hou-003-001":
            alts = list(p.get("zhAlternatives") or [])
            for cand in ("我預計在{date}退租，請問退租手續要怎麼辦？", "請問點交手續要怎麼辦？"):
                if cand not in alts:
                    alts.append(cand)
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (退房手續 vs 退租手續 / 點交手續)")

        elif pid == "wrk-006-001":
            alts = list(p.get("zhAlternatives") or [])
            cand = "主管不好意思，這項工作對我來說太重了，我擔心會發生職災。"
            if cand not in alts:
                alts.append(cand)
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (體力負擔太大 vs 太重了)")

        elif pid == "wrk-009-002":
            alts = list(p.get("zhAlternatives") or [])
            cand = "請問如果我想合法轉換雇主，需要辦理哪些手續？"
            if cand not in alts:
                alts.append(cand)
            p["zhAlternatives"] = alts
            _append_note(p, "cần người Đài chọn (僱主 vs 雇主)")

        if json.dumps(p, ensure_ascii=False, sort_keys=True) != orig_snapshot:
            _recompute_derived(p, slots_catalog)
            changed_ids.append(pid)

    # Full Tier-1 lint check across ALL 4 datasets
    all_records = []
    for fn in ("data/pilot_khan_cap.json", "data/pilot_kham_benh.json", "data/pilot_dot3.json"):
        all_records.extend(json.loads(Path(fn).read_text(encoding="utf-8"))["phrases"])
    all_records.extend(data["phrases"])
    errs, warns = lint_phrase_records(all_records, fail_on_error=True)

    data["meta"]["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    DOT4_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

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
