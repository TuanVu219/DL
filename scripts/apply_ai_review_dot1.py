"""Apply external AI review (reviewerType='ai_review', reviewed=False) + safety/definite/consistency fixes to Đợt 1.

- Archives data/pilot_khan_cap.json -> data/archive/pilot_khan_cap_v1.1.json before modifying.
- Fixes Tier-1 safety errors (emg-005-004, emg-005-006) so no phrase/reply encourages physical intervention.
- Applies definite fixes (emg-004-004, emg-004-006, emg-004-002, emg-006-004, emg-008-002).
- Unifies 錢包 -> 皮夾 across all 50 phrases.
- Adds remaining AI rewrite suggestions into zhAlternatives with 'đề xuất AI, cần người Đài chọn' (NEVER changing main zh).
- Populates reviewerType='ai_review' and the 4 issue fields (languageIssue, pronunciationIssue, dataIssue, businessIssue).
- Strictly keeps reviewed=False on ALL 50 phrases.
- Recomputes all deterministic fields & runs full Tier-1 Taiwan + Safety lint.
"""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.export_review_csv import export_review_batches
from scripts.pilot_generate import ALLOWED_EMERGENCY_NUMBERS
from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.schema import Phrase, PhraseDataset, PhraseDatasetMeta, ReplyItem, VIREAD_VERSION
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import (
    detect_unverified_entities,
    extract_numbers_3plus,
    lint_phrase_records,
    lint_taiwan_text,
    normalize_to_taiwan,
)
from scripts.viread_gen import generate_viread

SRC_PATH = Path("data/pilot_khan_cap.json")
ARCHIVE_V11 = Path("data/archive/pilot_khan_cap_v1.1.json")
REVIEW_DATE = "2026-11-30"


def _append_unique(lst: list[str], item: str) -> None:
    norm = normalize_to_taiwan(item.strip())
    if norm and norm not in lst:
        lst.append(norm)


def _unify_wallet(text: str) -> str:
    return text.replace("錢包", "皮夾")


def main() -> int:
    ARCHIVE_V11.parent.mkdir(parents=True, exist_ok=True)
    if not ARCHIVE_V11.exists():
        shutil.copy2(SRC_PATH, ARCHIVE_V11)

    raw_data = json.loads(ARCHIVE_V11.read_text(encoding="utf-8"))
    phrases: list[dict[str, Any]] = raw_data["phrases"]

    # Structured AI review issues by phrase ID (reviewerType="ai_review", reviewed=False!)
    ai_issues: dict[str, dict[str, str]] = {
        "emg-005-004": {
            "businessIssue": "Lỗi an toàn nghiêm trọng: bản cũ yêu cầu người xung quanh giữ/vây/bắt người (不要讓那個人走, 抓住, 圍住) — đã thay bằng nhờ báo cảnh sát 110 và gọi保全/站務人員.",
        },
        "emg-005-006": {
            "businessIssue": "Lỗi an toàn nghiêm trọng trong reply[0]: bản cũ khuyên giữ người (抓緊他) — đã thay bằng nhờ báo cảnh sát và gọi保全人員.",
        },
        "emg-004-004": {
            "languageIssue": "Bỏ '所有' dư thừa trong '裡面有所有重要證件' -> '裡面有重要證件'.",
        },
        "emg-004-006": {
            "languageIssue": "Sửa cụm không tự nhiên '排程站電話' -> '公車客服電話' trong reply[1].",
        },
        "emg-004-002": {
            "dataIssue": "Đã bỏ tên cơ quan chưa xác minh '警廣' khỏi reply[1], chỉ giữ cách nói chung '警察局'.",
        },
        "emg-006-004": {
            "dataIssue": "Bổ sung '1955' vào zhAlternatives[0] để khớp đủ '110 và 1955' của câu chính.",
        },
        "emg-008-002": {
            "businessIssue": "Bản cũ gợi ý 1955 trực tiếp sắp xếp chỗ ở và nhắc '社會局' — đã sửa đúng vai 1955 (tư vấn & chuyển tiếp) và bỏ tên cơ quan chưa xác minh.",
        },
        "emg-006-007": {
            "languageIssue": "Lệch Việt-Trung: vi có 'can thiệp tự do cá nhân' nhưng zh lặp ý đe dọa ('恐嚇而且被威脅'); đã thêm đề xuất AI vào zhAlternatives, cần người Đài chọn / chốt sửa vi hoặc zh.",
        },
        "emg-005-003": {
            "languageIssue": "Lệch sắc thái Việt-Trung: vi 'đụng chạm thô lỗ' nhẹ hơn zh '偷摸我' (sàm sỡ/sờ soạng); đề xuất sửa vi rõ mức độ khẩn cấp hơn.",
        },
        "emg-002-006": {
            "languageIssue": "Nghĩa khớp, nhưng zh chính '嚴重受損' hơi văn viết; đã có phương án khẩu ngữ '我的車撞壞了，請幫忙聯絡拖吊車！' trong zhAlternatives.",
        },
        "emg-002-005": {
            "languageIssue": "Lệch nhẹ Việt-Trung: vi 'ngã văng ra đường, bị gãy xương rồi' hơi phóng đại/khẳng định chắc so với zh '撞倒在地' và thực tế hiện trường ('好像骨折了').",
        },
        "emg-001-006": {
            "dataIssue": "Thống nhất 錢包->皮夾; đồng bộ zhAlternatives[0] bổ sung 居留證 để khớp vi.",
        },
        "emg-004-005": {
            "dataIssue": "Thống nhất 錢包->皮夾 trong zh chính để đồng nhất toàn bộ dữ liệu.",
        },
    }

    wallet_changes = 0
    for p in phrases:
        pid = p["id"]

        # 1. Wallet unification: 錢包 -> 皮夾 across zh, zhAlternatives, replies[*].zh
        if "錢包" in p["zh"]:
            p["zh"] = _unify_wallet(p["zh"])
            wallet_changes += 1
        new_alts = []
        for a in p.get("zhAlternatives") or []:
            if "錢包" in a:
                wallet_changes += 1
            new_alts.append(_unify_wallet(a))
        p["zhAlternatives"] = new_alts
        for r in p.get("replies") or []:
            if "錢包" in r["zh"]:
                r["zh"] = _unify_wallet(r["zh"])
                wallet_changes += 1

        # 2. Tier-1 Safety replacements (HIGHEST PRIORITY)
        if pid == "emg-005-004":
            p["vi"] = "Tôi bị xâm hại, xin giúp tôi báo cảnh sát hoặc gọi nhân viên an ninh!"
            p["zh"] = "我被侵犯了，請幫我報警或找保全！"
            p["zhAlternatives"] = ["我被性騷擾了，請幫我叫警察或站務人員！"]
            p["replies"] = [
                {
                    "zh": "別怕，我馬上幫你報警並通知站務人員！",
                    "vi": "Đừng sợ, tôi báo cảnh sát và gọi nhân viên nhà ga giúp bạn ngay!",
                },
                {
                    "zh": "已經報警了，警察馬上到。",
                    "vi": "Đã báo cảnh sát rồi, cảnh sát tới ngay.",
                },
            ]

        if pid == "emg-005-006":
            p["replies"][0] = {
                "zh": "我立刻幫你報警並通知保全人員！",
                "vi": "Tôi báo cảnh sát và gọi nhân viên bảo vệ giúp bạn ngay!",
            }

        # 3. Definite fixes
        if pid == "emg-004-004":
            p["zh"] = p["zh"].replace("裡面有所有重要證件", "裡面有重要證件")
            p["vi"] = "Tôi bị rơi mất túi xách tại {place}, bên trong có giấy tờ quan trọng!"

        if pid == "emg-004-006":
            for r in p["replies"]:
                if "排程站電話" in r["zh"]:
                    r["zh"] = r["zh"].replace("排程站電話", "公車客服電話")
                    r["vi"] = "Tôi giúp bạn tìm số tổng đài chăm sóc khách hàng của tuyến xe buýt này trên mạng."

        if pid == "emg-004-002":
            for r in p["replies"]:
                if "警廣" in r["zh"]:
                    r["zh"] = "我幫你打電話給警察局尋求協助。"
                    r["vi"] = "Tôi giúp bạn gọi điện cho đồn cảnh sát để tìm hỗ trợ."

        if pid == "emg-006-004":
            p["zhAlternatives"] = ["我遭到肢體暴力，請幫我打110和1955！"]

        if pid == "emg-008-002":
            p["replies"][0] = {
                "zh": "我幫你打1955諮詢並協助轉介，也可以請警察幫忙。",
                "vi": "Tôi giúp bạn gọi 1955 để tư vấn và hỗ trợ chuyển tiếp, hoặc nhờ cảnh sát giúp đỡ.",
            }

        # 4. Remaining AI rewrite suggestions -> zhAlternatives ONLY (do NOT change main zh!)
        if pid == "emg-006-007":
            _append_unique(p["zhAlternatives"], "我被威脅而且限制人身自由，請幫我打1955！")

        if pid == "emg-001-006":
            p["zhAlternatives"] = ["我的皮夾和居留證不見了，請問最近的派出所在哪裡？"]

        if pid == "emg-002-005":
            _append_unique(p["zhAlternatives"], "有人被車撞倒了，好像骨折了，請快叫119！")

        if pid == "emg-005-003":
            _append_unique(p["zhAlternatives"], "那個人剛剛摸我，請幫我叫站務人員或報警！")

    slots_catalog = load_slots_data()
    rebuilt: list[Phrase] = []

    for raw_p in phrases:
        pid = raw_p["id"]
        vi = str(raw_p["vi"]).strip()
        zh = normalize_to_taiwan(str(raw_p["zh"]).strip())
        alts = list(dict.fromkeys(normalize_to_taiwan(str(a).strip()) for a in (raw_p.get("zhAlternatives") or []) if str(a).strip()))

        replies = [
            ReplyItem(
                zh=normalize_to_taiwan(str(r["zh"]).strip()),
                pinyin=generate_pinyin(normalize_to_taiwan(str(r["zh"]).strip()), number_one_reading="yao"),
                vi=str(r["vi"]).strip(),
            )
            for r in (raw_p.get("replies") or [])
        ]

        py = generate_pinyin(zh, number_one_reading="yao")
        py_spoken, _ = generate_spoken_pinyin(zh, number_one_reading="yao")
        viread, vr_warns = generate_viread(zh, number_one_reading="yao")
        detected_slots = list(dict.fromkeys(re.findall(r"\{([a-z0-9_]+)\}", zh)))
        slot_variants = (
            render_slot_variants(vi, zh, slots_catalog=slots_catalog, number_one_reading="yao")
            if detected_slots
            else []
        )

        # Structured 4 issue fields + pronunciation auto-note
        iss = ai_issues.get(pid, {})
        lang_issue = iss.get("languageIssue", "")
        data_issue = iss.get("dataIssue", "")
        biz_issue = iss.get("businessIssue", "")
        pron_parts: list[str] = []
        if any("chuỗi ≥3 thanh 3" in w for w in vr_warns):
            pron_parts.append(next(w for w in vr_warns if "chuỗi ≥3 thanh 3" in w))
        if any("đa âm - cần người xác nhận" in w for w in vr_warns):
            pron_parts.append(next(w for w in vr_warns if "đa âm - cần người xác nhận" in w))
        if any("cần người Đài xác nhận cách đọc số" in w for w in vr_warns):
            pron_parts.append("cần người Đài xác nhận cách đọc số 1 (yao vs yi)")
        pron_issue = "; ".join(pron_parts)

        # Rebuild reviewNotes preserving key flags & tagging [ai_review 2026-11-30]
        notes_parts: list[str] = []
        unverified_entities: list[str] = []
        for txt in [zh, *alts, *(r.zh for r in replies)]:
            for ent in detect_unverified_entities(txt):
                if ent not in unverified_entities:
                    unverified_entities.append(ent)
        if unverified_entities:
            notes_parts.append(f"tên riêng chưa xác minh ({', '.join(unverified_entities)})")

        matched_nums = (
            extract_numbers_3plus(zh)
            + extract_numbers_3plus(vi)
            + [n for r in replies for n in (extract_numbers_3plus(r.zh) + extract_numbers_3plus(r.vi))]
        )
        allowed_hits = sorted({n for n in matched_nums if n in ALLOWED_EMERGENCY_NUMBERS})
        if allowed_hits:
            notes_parts.append(f"cần xác minh nguồn (Giai đoạn E: {', '.join(allowed_hits)})")
            notes_parts.append(f"cần người Đài xác nhận cách đọc số ({', '.join(allowed_hits)})")

        if any("chuỗi ≥3 thanh 3" in w for w in vr_warns):
            notes_parts.append("Cần duyệt nhịp biến điệu chuỗi ≥3 thanh 3")
        if any("đa âm - cần người xác nhận" in w for w in vr_warns):
            notes_parts.append(next(w for w in vr_warns if "đa âm - cần người xác nhận" in w))

        # Keep existing "cần người Đài chọn" / Phase E agency notes
        orig_notes = str(raw_p.get("reviewNotes") or "")
        for seg in [s.strip() for s in orig_notes.split("|") if s.strip()]:
            if any(k in seg for k in ("cần người Đài chọn", "tên văn phòng đại diện", "[FLAG")):
                if seg not in notes_parts:
                    notes_parts.append(seg)

        if pid in ("emg-006-007", "emg-005-003", "emg-002-006", "emg-002-005"):
            notes_parts.append("đề xuất AI, cần người Đài chọn")

        if iss:
            summary_bits = [v for v in (biz_issue, data_issue, lang_issue) if v]
            notes_parts.append(f"[ai_review {REVIEW_DATE}] " + " ; ".join(summary_bits))

        rebuilt.append(
            Phrase(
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
                reviewerType="ai_review",
                languageIssue=lang_issue,
                pronunciationIssue=pron_issue,
                dataIssue=data_issue,
                businessIssue=biz_issue,
                reviewNotes=" | ".join(notes_parts),
            )
        )

    phrase_dicts = [p.model_dump(by_alias=True) for p in rebuilt]
    errors, warnings = lint_phrase_records(phrase_dicts, fail_on_error=True)

    dataset = PhraseDataset(
        meta=PhraseDatasetMeta(
            viReadVersion=VIREAD_VERSION,
            numberOneReading="yao",
            seed=raw_data["meta"].get("seed", 42),
            generatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            phase="B-pilot-khan-cap-v1.2-ai-review-safety-fixed",
        ),
        phrases=rebuilt,
    )
    SRC_PATH.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    export_review_batches(SRC_PATH, review_dir=Path("review"), batch_size=100)

    print(
        json.dumps(
            {
                "archived_v11": ARCHIVE_V11.as_posix(),
                "total_phrases": len(rebuilt),
                "all_reviewed_false": all(p.reviewed is False for p in rebuilt),
                "all_reviewerType_ai": all(p.reviewerType == "ai_review" for p in rebuilt),
                "wallet_replacements_to_pijia": wallet_changes,
                "tier1_errors_after_fix": len(errors),
                "tier2_warnings_after_fix": len(warnings),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
