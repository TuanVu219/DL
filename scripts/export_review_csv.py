"""Export review/review_batch_XX.csv for native Taiwanese reviewers and import reviewed CSVs back."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.taiwan_lint import lint_phrase_records, normalize_to_taiwan
from scripts.viread_gen import generate_viread

# Priority order per Spec Section G: Khẩn cấp -> Y tế -> Công việc -> Giấy tờ/Ngân hàng -> rest
CATEGORY_PRIORITY: dict[str, int] = {
    "khan-cap": 1,
    "kham-benh": 2,
    "cong-viec": 3,
    "giay-to-ngan-hang": 4,
    "nha-o": 5,
    "giao-thong": 6,
    "an-uong": 7,
    "mua-sam": 8,
    "truong-hoc": 9,
    "xa-giao": 10,
    "lam-dep": 11,
    "du-lich": 12,
}

CSV_COLUMNS = [
    "id",
    "vi",
    "zh",
    "replies",
    "tự nhiên(1-5)",
    "cần sửa",
    "câu sửa",
    "ghi chú",
]


def _format_replies(replies: list[dict]) -> str:
    return " || ".join(f"{r.get('zh', '')} ({r.get('vi', '')})" for r in (replies or []))


def _review_sort_key(p: dict) -> tuple:
    cat_prio = CATEGORY_PRIORITY.get(p.get("category", ""), 99)
    notes = str(p.get("reviewNotes", "") or "")
    warns = p.get("viReadWarn") or []
    score = p.get("evalScore")
    is_flagged = 0 if ("[FLAG" in notes or (score is not None and score < 4.0)) else 1
    has_polyphone = 0 if any("đa âm - cần người xác nhận" in w for w in warns) else 1
    score_val = float(score) if score is not None else 9.9
    return (cat_prio, is_flagged, has_polyphone, score_val, p.get("id", ""))


def export_review_batches(
    dataset_path: Path,
    review_dir: Path = Path("review"),
    batch_size: int = 100,
) -> list[Path]:
    """Export prioritized review_batch_XX.csv files (UTF-8 with BOM for Excel compatibility).

    Within each category priority, bubbles flagged / low-score / polyphone-watchlist phrases to the top.
    """
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    phrases = list(data.get("phrases", []))
    phrases.sort(key=_review_sort_key)

    review_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for batch_idx in range(0, len(phrases), batch_size):
        chunk = phrases[batch_idx : batch_idx + batch_size]
        num = (batch_idx // batch_size) + 1
        out_csv = review_dir / f"review_batch_{num:02d}.csv"
        with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for p in chunk:
                notes = p.get("reviewNotes", "") or ""
                alts = p.get("zhAlternatives") or []
                if alts:
                    notes = f"{notes} | Phương án khác: {' / '.join(alts)}".strip(" |")
                writer.writerow(
                    {
                        "id": p["id"],
                        "vi": p["vi"],
                        "zh": p["zh"],
                        "replies": _format_replies(p.get("replies", [])),
                        "tự nhiên(1-5)": "",
                        "cần sửa": "",
                        "câu sửa": "",
                        "ghi chú": notes,
                    }
                )
        written.append(out_csv)
    return written


def import_review_csv(
    dataset_path: Path,
    reviewed_csv: Path,
    reviewer_id: str = "tw-reviewer-01",
) -> dict[str, int]:
    """Re-import a completed Taiwanese review CSV back into the JSON dataset.

    Updates reviewed=True, reviewedBy, reviewedAt, reviewNotes, and if 'câu sửa' is provided,
    re-runs Taiwan lint + deterministic pinyin/pinyinSpoken/viRead!
    """
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in data.get("phrases", [])}
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    updated = 0
    edited = 0
    with reviewed_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            pid = (row.get("id") or "").strip()
            if pid not in by_id:
                continue
            score = (row.get("tự nhiên(1-5)") or "").strip()
            need_fix = (row.get("cần sửa") or "").strip().lower()
            fixed_zh = (row.get("câu sửa") or "").strip()
            note = (row.get("ghi chú") or "").strip()
            if not (score or need_fix or fixed_zh or note):
                continue

            p = by_id[pid]
            if fixed_zh:
                p["zh"] = normalize_to_taiwan(fixed_zh)
                p["pinyin"] = generate_pinyin(p["zh"])
                p["pinyinSpoken"], _ = generate_spoken_pinyin(p["zh"])
                p["viRead"], p["viReadWarn"] = generate_viread(p["zh"])
                edited += 1

            p["reviewed"] = True
            p["reviewedBy"] = reviewer_id
            p["reviewedAt"] = now_iso
            if score:
                note = f"[tw_score={score}] {note}".strip()
            p["reviewNotes"] = note
            updated += 1

    lint_phrase_records(data["phrases"], fail_on_error=True)
    dataset_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"reviewed_updated": updated, "zh_edited": edited}
