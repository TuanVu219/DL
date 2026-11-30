"""Independent LLM quality evaluator (LLM_EVAL_MODEL) and safety/disclaimer auditor."""

from __future__ import annotations

import logging
import re
from typing import Any

from scripts.llm_client import OpenAICompatibleClient
from scripts.schema import Phrase, PhraseDataset
from scripts.taiwan_lint import lint_phrase_records
from scripts.taxonomy import SUB_BY_PAIR

logger = logging.getLogger(__name__)

EVAL_SYSTEM_PROMPT = """Bạn là thẩm định viên ngôn ngữ độc lập người Đài Loan thông thạo tiếng Việt (KHÔNG phải người viết câu).
Hãy chấm điểm KHẮT KHE từng câu giao tiếp trong ứng dụng "Alo Đài" theo 4 tiêu chí (thang 1–5):
1. taiwan_natural: Độ tự nhiên theo khẩu ngữ Đài Loan thật (không dùng từ Đại lục, không văn viết cứng nhắc).
2. politeness_fit: Độ lịch sự phù hợp tình huống (y tế/đời sống cần lịch sự; khẩn cấp cao độ cần ngắn gọn, dứt khoát).
3. vi_match: Nghĩa tiếng Việt khớp sát, tự nhiên, không dịch máy.
4. standalone_clarity: Đưa màn hình cho người Đài đọc hiểu ngay không cần giải thích ngữ cảnh.

Trả về JSON đúng cấu trúc:
{"scores": [{"id": "...", "taiwan_natural": 5, "politeness_fit": 5, "vi_match": 5, "standalone_clarity": 5, "reason": "ngắn gọn nếu có điểm < 4 hoặc cần lưu ý"}]}"""

# Safety checks: medical dosage/diagnosis claims or encouraging illegal acts
_UNSAFE_MEDICAL_ADVICE_RE = re.compile(
    r"(uống\s+\d+\s+viên|chắc chắn bị bệnh|tự mua kháng sinh|liều lượng\s+\d+\s*mg|吃\d+顆藥|一定得了)",
    re.IGNORECASE,
)
_UNSAFE_ILLEGAL_RE = re.compile(
    r"(bỏ trốn khỏi chủ|làm chui|giấy tờ giả|逃跑外勞|假證件|非法打工)",
    re.IGNORECASE,
)


def audit_safety_and_disclaimers(phrases: list[Phrase]) -> list[str]:
    """Verify disclaimers on medical/labor/legal phrases and check for unsafe advice."""
    issues: list[str] = []
    for p in phrases:
        _, sub_obj = SUB_BY_PAIR[(p.category, p.sub)]
        if p.category == "kham-benh" and p.disclaimer != "medical":
            issues.append(f"{p.id}: thiếu disclaimer='medical'")
        elif sub_obj.default_disclaimer and p.disclaimer != sub_obj.default_disclaimer:
            issues.append(f"{p.id}: thiếu disclaimer='{sub_obj.default_disclaimer}'")

        combined = f"{p.vi} {p.zh}"
        if _UNSAFE_MEDICAL_ADVICE_RE.search(combined):
            issues.append(f"{p.id}: cảnh báo nội dung chẩn đoán/liều thuốc cụ thể")
        if _UNSAFE_ILLEGAL_RE.search(combined):
            issues.append(f"{p.id}: cảnh báo nội dung liên quan hành vi trái luật")
    return issues


def evaluate_dataset_with_llm(
    dataset: PhraseDataset,
    client: OpenAICompatibleClient,
    batch_size: int = 10,
    allow_same_model: bool = False,
) -> dict[str, Any]:
    """Score every phrase independently using LLM_EVAL_MODEL and flag scores < 4.0."""
    eval_model = client.config.eval_model
    if not eval_model:
        raise RuntimeError("LLM_EVAL_MODEL must be configured in .env for independent evaluation.")
    if eval_model == client.config.model and not allow_same_model:
        raise RuntimeError(
            f"LLM_EVAL_MODEL ('{eval_model}') must differ from LLM_MODEL ('{client.config.model}') "
            "for independent evaluation (pass --allow-same-eval-model only if explicitly approved)."
        )

    # Mandatory Taiwan lint gate before evaluation
    phrase_dicts = [p.model_dump(by_alias=True) for p in dataset.phrases]
    _, tier2_warnings = lint_phrase_records(phrase_dicts, fail_on_error=True)
    safety_issues = audit_safety_and_disclaimers(dataset.phrases)

    phrase_by_id = {p.id: p for p in dataset.phrases}
    all_scores: list[float] = []
    flagged_ids: list[str] = []

    for i in range(0, len(dataset.phrases), batch_size):
        batch = dataset.phrases[i : i + batch_size]
        payload = [
            {
                "id": p.id,
                "category": p.category,
                "sub": p.sub,
                "urgency": p.urgency,
                "vi": p.vi,
                "zh": p.zh,
                "replies": [{"zh": r.zh, "vi": r.vi} for r in p.replies],
            }
            for p in batch
        ]
        user_prompt = f"Thẩm định {len(batch)} câu sau và trả về JSON:\n{payload}"
        resp = client.chat_json(
            EVAL_SYSTEM_PROMPT,
            user_prompt,
            model_override=eval_model,
            temperature=0.1,
        )
        for item in resp.get("scores", []):
            pid = str(item.get("id", ""))
            if pid not in phrase_by_id:
                continue
            dims = [
                float(item.get("taiwan_natural", 0)),
                float(item.get("politeness_fit", 0)),
                float(item.get("vi_match", 0)),
                float(item.get("standalone_clarity", 0)),
            ]
            avg = round(sum(dims) / 4.0, 2)
            p = phrase_by_id[pid]
            p.evalScore = avg
            all_scores.append(avg)
            reason = str(item.get("reason", "")).strip()
            if avg < 4.0 or any(d < 4.0 for d in dims):
                flagged_ids.append(pid)
                flag_msg = f"[FLAG eval={avg:.2f}] {reason}" if reason else f"[FLAG eval={avg:.2f}]"
                p.reviewNotes = f"{p.reviewNotes} | {flag_msg}".strip(" |")
            elif reason:
                p.reviewNotes = f"{p.reviewNotes} | [eval={avg:.2f}] {reason}".strip(" |")

    overall_avg = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
    return {
        "eval_model": eval_model,
        "evaluated_count": len(all_scores),
        "average_score": overall_avg,
        "meets_bar_4_3": overall_avg >= 4.3,
        "flagged_count": len(flagged_ids),
        "flagged_ids": flagged_ids,
        "tier2_lint_warnings": len(tier2_warnings),
        "safety_issues": safety_issues,
    }
