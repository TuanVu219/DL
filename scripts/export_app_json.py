"""Export clean app-ready bundle data/app/phrases.json from pilot datasets.

Enforces strict app-release gates:
- Real JSON arrays for `phrases`, `replies`, `zhAlternatives`, `routing`, `slots`, `slotVariants`.
- Every phrase has `reviewed`, `urgency`, `routing`, `slots`.
- BLOCKS any phrase containing placeholder characters (＿＿＿, ___, TODO, TBD, 待填) in zh/vi/alts/replies,
  any undeclared {slot} placeholder, or `status`/`qualityFlag` == 'blocked'.
- Runs full Tier-1 Taiwan + safety + reply + anomaly lint before writing.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.schema import VIREAD_VERSION
from scripts.taiwan_lint import lint_phrase_records

PLACEHOLDER_RE = re.compile(r"(?:＿＿+|___+|\bTODO\b|\bTBD\b|待填|\[待|（待)", re.IGNORECASE)
SLOT_TOKEN_RE = re.compile(r"\{([a-z0-9_]+)\}")

DEFAULT_INPUTS: tuple[Path, ...] = (
    Path("data/pilot_khan_cap.json"),
    Path("data/pilot_kham_benh.json"),
    Path("data/pilot_giao_thong.json"),
    Path("data/pilot_an_uong.json"),
    Path("data/pilot_dot3.json"),
    Path("data/pilot_cong_viec.json"),
    Path("data/pilot_nha_o.json"),
    Path("data/pilot_dot4.json"),
    Path("data/pilot_sinh_vien.json"),
    Path("data/pilot_cua_hang_tien_loi.json"),
    Path("data/pilot_dot5.json"),
)
APP_OUT_PATH = Path("data/app/phrases.json")
APP_REPORT_PATH = Path("sources/app_export_report.json")


def check_app_block_reason(p: dict[str, Any]) -> str | None:
    """Return block reason if phrase must NOT be exported to app JSON, else None."""
    if str(p.get("qualityFlag", "")).lower() == "blocked" or str(p.get("status", "")).lower() == "blocked":
        return "status_blocked"

    texts = [
        ("zh", str(p.get("zh", ""))),
        ("vi", str(p.get("vi", ""))),
        *((f"zhAlternatives[{i}]", str(a)) for i, a in enumerate(p.get("zhAlternatives") or [])),
        *((f"replies[{i}].zh", str(r.get("zh", ""))) for i, r in enumerate(p.get("replies") or []) if isinstance(r, dict)),
        *((f"replies[{i}].vi", str(r.get("vi", ""))) for i, r in enumerate(p.get("replies") or []) if isinstance(r, dict)),
    ]
    for field, txt in texts:
        m = PLACEHOLDER_RE.search(txt)
        if m:
            return f"placeholder_found:{field}:{m.group(0)}"

    declared_slots = set(p.get("slots") or [])
    used_zh_slots = set(SLOT_TOKEN_RE.findall(str(p.get("zh", ""))))
    used_vi_slots = set(SLOT_TOKEN_RE.findall(str(p.get("vi", ""))))
    undeclared = (used_zh_slots | used_vi_slots) - declared_slots
    if undeclared:
        return f"undeclared_slot:{','.join(sorted(undeclared))}"
    if declared_slots and not (p.get("slotVariants") or []):
        return "missing_slot_variants"

    return None


def export_app_phrases(
    inputs: tuple[Path, ...] = DEFAULT_INPUTS,
    out_path: Path = APP_OUT_PATH,
) -> dict[str, Any]:
    kept: list[dict[str, Any]] = []
    blocked: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    for src in inputs:
        if not src.exists():
            continue
        data = json.loads(src.read_text(encoding="utf-8"))
        for p in data.get("phrases", []):
            pid = str(p.get("id", ""))
            if pid in seen_ids:
                continue
            seen_ids.add(pid)
            reason = check_app_block_reason(p)
            if reason is not None:
                blocked.append({"id": pid, "reason": reason, "zh": str(p.get("zh", ""))})
                continue

            # Ensure real JSON arrays & required app fields
            app_item: dict[str, Any] = {
                "id": pid,
                "category": p["category"],
                "sub": p["sub"],
                "vi": p["vi"],
                "zh": p["zh"],
                "zhAlternatives": list(p.get("zhAlternatives") or []),
                "pinyin": p["pinyin"],
                "pinyinSpoken": p.get("pinyinSpoken"),
                "viRead": p.get("viRead", ""),
                "viReadWarn": list(p.get("viReadWarn") or []),
                "replies": [
                    {"zh": r["zh"], "pinyin": r["pinyin"], "vi": r["vi"]}
                    for r in (p.get("replies") or [])
                    if isinstance(r, dict)
                ],
                "tags": list(p.get("tags") or []),
                "slots": list(p.get("slots") or []),
                "slotVariants": list(p.get("slotVariants") or []),
                "register": p.get("register", "polite"),
                "urgency": p.get("urgency", "normal"),
                "disclaimer": p.get("disclaimer"),
                "routing": list(p.get("routing") or []),
                "reviewed": bool(p.get("reviewed", False)),
                "generatorModel": p.get("generatorModel") or (p.get("source") or {}).get("author"),
                "regenerateWhenStrongModelAvailable": bool(p.get("regenerateWhenStrongModelAvailable", False)),
                "source": p["source"],
            }
            kept.append(app_item)

    # Full Tier-1 lint on exported app phrases
    lint_phrase_records(kept, fail_on_error=True)

    payload = {
        "meta": {
            "project": "Alo Đài",
            "viReadVersion": VIREAD_VERSION,
            "numberOneReading": "yao",
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "totalPhrases": len(kept),
            "blockedCount": len(blocked),
            "reviewedCount": sum(1 for p in kept if p["reviewed"]),
            "unreviewedNotice": "Dữ liệu đang chờ người Đài bản xứ duyệt (reviewed=false).",
        },
        "phrases": kept,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "output": out_path.as_posix(),
        "total_exported": len(kept),
        "total_blocked": len(blocked),
        "blocked": blocked,
    }
    APP_REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(export_app_phrases(), ensure_ascii=False, indent=2))
