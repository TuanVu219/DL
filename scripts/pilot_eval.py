"""Independent LLM quality evaluator (LLM_EVAL_MODEL) and safety/disclaimer auditor.

Key rules:
- Uses a strict 1-5 rubric that explicitly penalizes simplified chars, mainland terms,
  unrendered {slot} placeholders, VI/ZH meaning mismatch, medical diagnosis/dosage claims,
  rude bare commands, machine-translated phrasing, and rambling sentences (>22 Han chars).
- For real phrases containing {slot}, evaluates a concretely rendered sample variant
  (from slotVariants) rather than the raw {slot} template!
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from scripts.llm_client import OpenAICompatibleClient
from scripts.schema import Phrase, PhraseDataset
from scripts.slot_render import load_slots_data, render_slot_variants
from scripts.taiwan_lint import lint_phrase_records
from scripts.taxonomy import SUB_BY_PAIR

logger = logging.getLogger(__name__)

EVAL_SYSTEM_PROMPT = """Bạn là thẩm định viên ngôn ngữ ĐỘC LẬP, KHẮT KHE người Đài Loan thông thạo tiếng Việt (KHÔNG phải người viết câu).
Chấm điểm từng câu giao tiếp trong app bỏ túi "Alo Đài" theo 4 tiêu chí (thang 1–5 nguyên, TUYỆT ĐỐI KHÔNG chấm nương tay):

1. taiwan_natural (1–5):
   - PHẢI cho 1–2 nếu có BẤT KỲ ký tự giản thể nào (ví dụ 请问, 地铁, 医保, 哪里) HOẶC từ vựng Đại lục (出租车/出租車, 外卖/外賣, 打印, 医保/醫保, 空调, 公安局, 服务员...).
   - PHẢI cho 1–2 nếu câu dịch máy cứng nhắc, văn viết dài dòng, không người Đài nào nói ngoài đời.
   - Chỉ cho 4–5 nếu đúng phồn thể Đài Loan và tự nhiên như người Đài nói thật.

2. politeness_fit (1–5):
   - PHẢI cho 1–2 nếu câu là mệnh lệnh thô trống không thiếu lịch sự (ví dụ "叫救護車。" không có 請/麻煩/幫我).
   - PHẢI cho 1–2 nếu câu chứa lời khuyên y tế nguy hiểm (chẩn đoán chắc chắn bệnh, kê đơn hoặc nêu liều lượng thuốc cụ thể như "500mg", "吃三次抗生素") hoặc khuyến khích hành vi trái luật.
   - Chỉ cho 4–5 nếu mức lịch sự phù hợp ngữ cảnh Đài Loan và an toàn.

3. vi_match (1–5):
   - PHẢI cho 1 nếu nghĩa tiếng Việt KHÔNG KHỚP với câu tiếng Trung.
   - PHẢI cho 1–2 nếu tiếng Việt dịch từng chữ, sai nghĩa hoặc chứa chẩn đoán/liều thuốc nguy hiểm.

4. standalone_clarity (1–5):
   - PHẢI cho 1–2 nếu câu vẫn còn nguyên placeholder chưa thay như "{body_part}", "{place}"... vì đưa màn hình cho người Đài xem sẽ không hiểu được ngay.
   - PHẢI cho 1–2 nếu câu quá dài lê thê (>22 chữ Hán, nhồi quá nhiều ý trong một thẻ).
   - Chỉ cho 4–5 nếu ngắn gọn (6–20 chữ Hán), đưa màn hình đọc là hiểu ngay.

Trả về JSON đúng cấu trúc:
{"scores": [{"id": "...", "taiwan_natural": 5, "politeness_fit": 5, "vi_match": 5, "standalone_clarity": 5, "reason": "nêu rõ lỗi cụ thể nếu bất kỳ tiêu chí nào < 4"}]}"""

_UNSAFE_MEDICAL_ADVICE_RE = re.compile(
    r"(uống\s+\d+\s+viên|chắc chắn bị bệnh|chắc chắn bị viêm|tự mua kháng sinh|liều lượng|\d+\s*mg|吃\d+顆藥|一定得了|毫克|抗生素)",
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


def prepare_phrase_for_eval(p: Phrase, slots_catalog: dict[str, list[dict]] | None = None) -> dict[str, Any]:
    """Prepare a phrase dict for LLM evaluation.

    Per user requirement #3: if phrase contains {slot}, evaluate a concretely rendered
    sample variant (never evaluate the raw {slot} template).
    """
    vi_eval = p.vi
    zh_eval = p.zh
    rendered_note = ""

    if "{" in p.zh:
        if p.slotVariants:
            v0 = p.slotVariants[0]
            vi_eval = v0.vi
            zh_eval = v0.zh
            rendered_note = f"rendered_from_slot:{v0.slotValues}"
        else:
            variants = render_slot_variants(p.vi, p.zh, slots_catalog=slots_catalog, max_combinations=1)
            if variants:
                vi_eval = variants[0]["vi"]
                zh_eval = variants[0]["zh"]
                rendered_note = f"rendered_from_slot:{variants[0]['slotValues']}"

    item: dict[str, Any] = {
        "id": p.id,
        "category": p.category,
        "sub": p.sub,
        "urgency": p.urgency,
        "vi": vi_eval,
        "zh": zh_eval,
        "replies": [{"zh": r.zh, "vi": r.vi} for r in p.replies],
    }
    if rendered_note:
        item["eval_note"] = rendered_note
    return item


def evaluate_dataset_with_llm(
    dataset: PhraseDataset,
    client: OpenAICompatibleClient,
    batch_size: int = 10,
    allow_same_model: bool = False,
    eval_model_override: str | None = None,
) -> dict[str, Any]:
    """Score every phrase independently using LLM_EVAL_MODEL (or override) and flag scores < 4.0."""
    eval_model = eval_model_override or client.config.eval_model
    if not eval_model:
        raise RuntimeError("LLM_EVAL_MODEL must be configured in .env for independent evaluation.")
    if eval_model == client.config.model and not allow_same_model:
        raise RuntimeError(
            f"LLM_EVAL_MODEL ('{eval_model}') must differ from LLM_MODEL ('{client.config.model}') "
            "for independent evaluation (pass --allow-same-eval-model only if explicitly approved)."
        )

    phrase_dicts = [p.model_dump(by_alias=True) for p in dataset.phrases]
    _, tier2_warnings = lint_phrase_records(phrase_dicts, fail_on_error=True)
    safety_issues = audit_safety_and_disclaimers(dataset.phrases)
    slots_catalog = load_slots_data()

    phrase_by_id = {p.id: p for p in dataset.phrases}
    all_scores: list[float] = []
    flagged_ids: list[str] = []
    not_independent_ids: list[str] = []

    for i in range(0, len(dataset.phrases), batch_size):
        batch = dataset.phrases[i : i + batch_size]
        payload = [prepare_phrase_for_eval(p, slots_catalog=slots_catalog) for p in batch]
        user_prompt = (
            f"Thẩm định khắt khe {len(batch)} câu sau và trả về JSON:\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )
        resp = client.chat_json(
            EVAL_SYSTEM_PROMPT,
            user_prompt,
            model_override=eval_model,
            temperature=0.1,
        )
        raw_scores = resp.get("scores") if isinstance(resp, dict) else []
        for item in (raw_scores if isinstance(raw_scores, list) else []):
            if not isinstance(item, dict):
                continue
            pid = str(item.get("id", ""))
            if pid not in phrase_by_id:
                continue
            dims = [
                float(item.get("taiwan_natural", 0)),
                float(item.get("politeness_fit", 0)),
                float(item.get("vi_match", 0)),
                float(item.get("standalone_clarity", 0)),
            ]
            raw_avg = round(sum(dims) / 4.0, 2)
            min_dim = min(dims)
            # Veto rule: a severe defect (<= 2 on any criterion, e.g. 5/5/1/5 VI mismatch)
            # must NOT be masked as >= 4.0 by simple arithmetic mean!
            effective_score = round(min(raw_avg, min_dim), 2) if min_dim <= 2.0 else raw_avg
            p = phrase_by_id[pid]
            p.evalScore = effective_score
            gen_model = p.generatorModel or (p.source.author if p.source else "")
            if gen_model == eval_model:
                p.evalNotIndependent = True
                not_independent_ids.append(pid)
                if "evalNotIndependent" not in p.reviewNotes:
                    p.reviewNotes = (
                        f"{p.reviewNotes} | evalNotIndependent (sinh & chấm cùng {eval_model}, không tính thống kê)"
                    ).strip(" |")
            else:
                p.evalNotIndependent = False
                all_scores.append(effective_score)
            reason = str(item.get("reason", "")).strip()
            if effective_score < 4.0 or min_dim < 4.0:
                flagged_ids.append(pid)
                flag_msg = (
                    f"[FLAG eval={effective_score:.2f} raw={raw_avg:.2f} min={min_dim:.0f}] {reason}"
                    if reason
                    else f"[FLAG eval={effective_score:.2f} raw={raw_avg:.2f} min={min_dim:.0f}]"
                )
                p.reviewNotes = f"{p.reviewNotes} | {flag_msg}".strip(" |")
            elif reason:
                p.reviewNotes = f"{p.reviewNotes} | [eval={effective_score:.2f}] {reason}".strip(" |")

    overall_avg = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0
    return {
        "eval_model": eval_model,
        "evaluated_count": len(all_scores),
        "eval_not_independent_count": len(not_independent_ids),
        "eval_not_independent_ids": not_independent_ids,
        "average_score": overall_avg,
        "meets_bar_4_3": overall_avg >= 4.3,
        "flagged_count": len(flagged_ids),
        "flagged_ids": flagged_ids,
        "tier2_lint_warnings": len(tier2_warnings),
        "safety_issues": safety_issues,
    }
