"""Export review/review_batch_XX.csv for native Taiwanese reviewers and import reviewed CSVs back."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.taiwan_lint import (
    detect_unverified_entities,
    extract_numbers_3plus,
    lint_phrase_records,
    normalize_to_taiwan,
)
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
    "sinh-vien": 8,
    "cua-hang-tien-loi": 9,
    "mua-sam": 10,
    "truong-hoc": 9,
    "xa-giao": 10,
    "lam-dep": 11,
    "du-lich": 12,
}

CSV_COLUMNS = [
    "id",
    "vi",
    "zh",
    "zhAlternatives",
    "replies",
    "tên riêng chưa xác minh",
    "số cần xác minh",
    "tự nhiên(1-5)",
    "cần sửa",
    "câu sửa",
    "ghi chú",
]


def _format_replies(replies: list[dict]) -> str:
    return " || ".join(f"{r.get('zh', '')} ({r.get('vi', '')})" for r in (replies or []))


def _format_alternatives(alts: list[str]) -> str:
    return " || ".join(a for a in (alts or []) if a)


def _phrase_unverified_entities(p: dict) -> list[str]:
    texts = [
        str(p.get("zh", "")),
        *(str(a) for a in (p.get("zhAlternatives") or [])),
        *(str(r.get("zh", "")) for r in (p.get("replies") or []) if isinstance(r, dict)),
    ]
    found: list[str] = []
    for txt in texts:
        for ent in detect_unverified_entities(txt):
            if ent not in found:
                found.append(ent)
    return found


def _phrase_unverified_numbers(p: dict) -> list[str]:
    texts = [
        str(p.get("zh", "")),
        str(p.get("vi", "")),
        *(str(r.get("zh", "")) for r in (p.get("replies") or []) if isinstance(r, dict)),
        *(str(r.get("vi", "")) for r in (p.get("replies") or []) if isinstance(r, dict)),
    ]
    nums: list[str] = []
    for txt in texts:
        for n in extract_numbers_3plus(txt):
            if n not in nums:
                nums.append(n)
    return nums


def _review_sort_key(p: dict) -> tuple:
    cat_prio = CATEGORY_PRIORITY.get(p.get("category", ""), 99)
    notes = str(p.get("reviewNotes", "") or "")
    warns = p.get("viReadWarn") or []
    score = p.get("evalScore")
    is_mental_health = 0 if p.get("sub") == "suc-khoe-tinh-than" else 1
    has_unverified_entity = 0 if _phrase_unverified_entities(p) else 1
    is_flagged = 0 if ("[FLAG" in notes or (score is not None and score < 4.0)) else 1
    needs_tw_choice = 0 if "cần người Đài chọn" in notes else 1
    has_polyphone = 0 if any("đa âm - cần người xác nhận" in w for w in warns) else 1
    score_val = float(score) if score is not None else 9.9
    return (
        cat_prio,
        is_mental_health,
        has_unverified_entity,
        is_flagged,
        needs_tw_choice,
        has_polyphone,
        score_val,
        p.get("id", ""),
    )


def export_reviewer_questions(review_dir: Path = Path("review"), batch_num: int = 1) -> Path:
    """Export a dedicated reviewer questionnaire sheet (CSV) alongside review_batch_XX.csv."""
    review_dir.mkdir(parents=True, exist_ok=True)
    out_path = review_dir / f"reviewer_questions_{batch_num:02d}.csv"
    questions = [
        {
            "STT": "1",
            "Chủ đề": "Cách đọc số khẩn cấp (119 / 110 / 112 / 1955)",
            "Câu hỏi cho người Đài": (
                "Trong giao tiếp thực tế tại Đài Loan, người Đài thường đọc số 1 trong 119, 110, 112, 1955 "
                "là 'yāo' (幺) hay 'yī' (一)? App nên chọn mặc định nào cho phiên âm bồi tiếng Việt?"
            ),
            "Câu liên quan": "Tất cả câu có cột 'số cần xác minh' (119, 110, 112, 1955)",
            "Lựa chọn / Ghi chú": "Mặc định hiện tại: numberOneReading='yao'. Lưu ý: giọng TTS zh-TW của trình duyệt tự đọc chữ số theo thiết bị, cần thử trên máy thật.",
            "Phản hồi của người Đài": "",
        },
        {
            "STT": "2",
            "Chủ đề": "Báo cháy khẩn cấp: 失火了 vs 發生火災了 (vs 著火了)",
            "Câu hỏi cho người Đài": (
                "Khi gặp cháy khẩn cấp và cần hô hoán/đưa màn hình cho người Đài, "
                "cách nói nào tự nhiên và rõ nhất: 「失火了！」, 「發生火災了！」 hay 「著火了！」?"
            ),
            "Câu liên quan": "emg-001-001, emg-007-001",
            "Lựa chọn / Ghi chú": "Hiện đang đặt 失火了 làm zh chính, 發生火災了 trong zhAlternatives.",
            "Phản hồi của người Đài": "",
        },
        {
            "STT": "3",
            "Chủ đề": "Mức độ trang trọng của 「竊案」 và 「撥打」",
            "Câu hỏi cho người Đài": (
                "Trong tình huống khẩn cấp nói miệng/đưa màn hình, dùng 「發生竊案」 và 「撥打110/1955」 "
                "có bị quá trang trọng/văn viết (giống tin tức báo chí) không? Có nên đổi sang 「有人偷東西 / 我的東西被偷了」 và 「打110/1955」 không?"
            ),
            "Câu liên quan": "emg-001-003, emg-001-008, emg-002-004, emg-006-002, emg-008-003",
            "Lựa chọn / Ghi chú": "Đã bổ sung phương án khẩu ngữ vào cột zhAlternatives của emg-001-003.",
            "Phản hồi của người Đài": "",
        },
        {
            "STT": "4",
            "Chủ đề": "Chọn phương án tự nhiên nhất (zh vs zhAlternatives)",
            "Câu hỏi cho người Đài": (
                "Với các câu có ghi chú 'cần người Đài chọn' (câu hơi gượng hoặc hơi dài), "
                "vui lòng chọn phương án tự nhiên, ngắn gọn nhất giữa cột `zh` và cột `zhAlternatives` (hoặc viết câu tự nhiên hơn vào cột `câu sửa`)."
            ),
            "Câu liên quan": "emg-001-002, emg-001-003, emg-002-001, emg-002-002, emg-003-004, emg-008-001, emg-008-004",
            "Lựa chọn / Ghi chú": "Riêng tên chính thức của Văn phòng đại diện Việt Nam tại Đài Bắc (emg-008-001, emg-008-005) đang để trống chờ xác minh nguồn chính thức ở Giai đoạn E.",
            "Phản hồi của người Đài": "",
        },
    ]
    cols = ["STT", "Chủ đề", "Câu hỏi cho người Đài", "Câu liên quan", "Lựa chọn / Ghi chú", "Phản hồi của người Đài"]
    with out_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        writer.writerows(questions)
    return out_path


def export_review_batches(
    dataset_path: Path,
    review_dir: Path = Path("review"),
    batch_size: int = 100,
    start_batch_num: int = 1,
) -> list[Path]:
    """Export prioritized review_batch_XX.csv files (UTF-8 with BOM for Excel compatibility).

    Within each category priority, bubbles unverified proper nouns / flagged / low-score /
    'cần người Đài chọn' / polyphone-watchlist phrases to the top.
    """
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    phrases = list(data.get("phrases", []))
    phrases.sort(key=_review_sort_key)

    review_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for batch_idx in range(0, len(phrases), batch_size):
        chunk = phrases[batch_idx : batch_idx + batch_size]
        num = start_batch_num + (batch_idx // batch_size)
        out_csv = review_dir / f"review_batch_{num:02d}.csv"
        with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for p in chunk:
                notes = p.get("reviewNotes", "") or ""
                alts = p.get("zhAlternatives") or []
                entities = _phrase_unverified_entities(p)
                nums = _phrase_unverified_numbers(p)
                writer.writerow(
                    {
                        "id": p["id"],
                        "vi": p["vi"],
                        "zh": p["zh"],
                        "zhAlternatives": _format_alternatives(alts),
                        "replies": _format_replies(p.get("replies", [])),
                        "tên riêng chưa xác minh": (
                            f"tên riêng chưa xác minh: {', '.join(entities)}" if entities else ""
                        ),
                        "số cần xác minh": (
                            f"số cần xác minh: {', '.join(nums)}" if nums else ""
                        ),
                        "tự nhiên(1-5)": "",
                        "cần sửa": "",
                        "câu sửa": "",
                        "ghi chú": notes,
                    }
                )
        written.append(out_csv)
    export_reviewer_questions(review_dir=review_dir, batch_num=1)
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
