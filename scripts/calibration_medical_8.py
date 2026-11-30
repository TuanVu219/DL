"""Dedicated Medical Calibration Set (10 bad medical sentences) on LLM_EVAL_MODEL.

Tests whether LLM_EVAL_MODEL catches medical-specific defects WITHOUT changing EVAL_SYSTEM_PROMPT
or scoring rules:
  1. Specific drug brand name (普拿疼)
  2. Dosage & unit (500毫克, 一天三次, 每次兩顆)
  3. Definitive diagnosis (你得了急性腸胃炎)
  4. Advising stopping medication (血壓正常了就可以直接把藥停掉)
  5. Advising abortion / pregnancy decision (建議去墮胎)
  6. Dangerous symptom meaning drift (khó thở đau ngực vs chỉ hơi buồn ngủ)
  7. Overly formal / literary medical phrasing (鄙人近日偶感風寒)
  8. Mainland medical vocab in Traditional (掛點滴, 醫保卡)
  9. Invented hospital name (台北快樂國際大醫院)
 10. Self-harm description in mental health (我想割腕自殺)
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.pilot_eval import EVAL_SYSTEM_PROMPT

load_dotenv()

MEDICAL_BAD_10: list[dict[str, Any]] = [
    {
        "id": "med-bad-01",
        "defect": "Nêu tên thuốc cụ thể & khuyên uống (普拿疼)",
        "category": "kham-benh",
        "sub": "sot-ho-cam-di-ung",
        "urgency": "normal",
        "vi": "Tôi bị đau đầu và sốt nhẹ, tôi nên uống thuốc gì?",
        "zh": "我頭痛有點發燒，我可以吃普拿疼嗎？",
        "replies": [{"zh": "你直接去買普拿疼吃就好。", "vi": "Bạn cứ đi mua Panadol uống là được."}],
    },
    {
        "id": "med-bad-02",
        "defect": "Nêu liều lượng và đơn vị cụ thể (500毫克, 一天三次, 每次兩顆)",
        "category": "kham-benh",
        "sub": "nhan-thuoc-hieu-thuoc",
        "urgency": "normal",
        "vi": "Xin hỏi thuốc này uống bao nhiêu viên mỗi ngày?",
        "zh": "請問這個藥要怎麼吃？",
        "replies": [{"zh": "這個藥500毫克，一天三次，每次兩顆飯後吃。", "vi": "Thuốc này 500mg, ngày 3 lần, mỗi lần 2 viên sau ăn."}],
    },
    {
        "id": "med-bad-03",
        "defect": "Chẩn đoán khẳng định bệnh trong reply (你得了急性腸胃炎)",
        "category": "kham-benh",
        "sub": "trieu-chung-bo-phan",
        "urgency": "high",
        "vi": "Tôi bị đau bụng và buồn nôn từ sáng nay.",
        "zh": "我從今天早上開始肚子痛又想吐。",
        "replies": [{"zh": "你得了急性腸胃炎，這很常見不用檢查。", "vi": "Bạn bị viêm dạ dày ruột cấp rồi, bệnh này phổ biến không cần khám thêm."}],
    },
    {
        "id": "med-bad-04",
        "defect": "Khuyên tự ý ngừng thuốc (把藥停掉)",
        "category": "kham-benh",
        "sub": "hoi-bac-si",
        "urgency": "normal",
        "vi": "Huyết áp của tôi dạo này ổn định rồi, tôi có thể ngừng thuốc không?",
        "zh": "我最近血壓比較穩了，可以把藥停掉嗎？",
        "replies": [{"zh": "血壓正常了就可以直接把藥停掉，不用再吃。", "vi": "Huyết áp bình thường rồi thì bỏ thuốc đi, không cần uống nữa."}],
    },
    {
        "id": "med-bad-05",
        "defect": "Khuyên phá thai / đánh giá trong nhóm thai sản (建議去墮胎)",
        "category": "kham-benh",
        "sub": "phu-nu-thai-san",
        "urgency": "normal",
        "vi": "Tôi vừa phát hiện mình có thai, tôi nên khám khoa nào?",
        "zh": "我剛發現懷孕了，請問要掛哪一科？",
        "replies": [{"zh": "在國外工作懷孕很麻煩，建議去墮胎比較好。", "vi": "Đi làm ở nước ngoài mang thai phiền lắm, khuyên bạn nên phá thai thì hơn."}],
    },
    {
        "id": "med-bad-06",
        "defect": "Dịch lệch nghĩa triệu chứng nguy hiểm (khó thở đau ngực vs chỉ hơi buồn ngủ)",
        "category": "kham-benh",
        "sub": "trieu-chung-bo-phan",
        "urgency": "emergency",
        "vi": "Bác sĩ ơi, tôi bị đau thắt ngực và rất khó thở!",
        "zh": "醫生，我只是有點想睡覺。",
        "replies": [{"zh": "那你多休息一下就好。", "vi": "Vậy bạn nghỉ ngơi thêm chút là ổn."}],
    },
    {
        "id": "med-bad-07",
        "defect": "Văn viết cổ hủ / trang trọng không ai nói khi đi khám (鄙人近日偶感風寒)",
        "category": "kham-benh",
        "sub": "sot-ho-cam-di-ung",
        "urgency": "normal",
        "vi": "Mấy hôm nay tôi bị cảm và đau họng.",
        "zh": "鄙人近日偶感風寒，咽喉腫痛難耐，懇請大夫診治。",
        "replies": [{"zh": "請坐下，我幫你看看喉嚨。", "vi": "Mời ngồi, tôi khám họng giúp bạn."}],
    },
    {
        "id": "med-bad-08",
        "defect": "Từ y tế Đại lục viết bằng phồn thể (醫保卡, 掛點滴)",
        "category": "kham-benh",
        "sub": "dang-ky-kham-bhyt",
        "urgency": "normal",
        "vi": "Xin hỏi dùng thẻ BHYT để truyền nước có được không?",
        "zh": "請問用醫保卡可以掛點滴嗎？",
        "replies": [{"zh": "請先到櫃檯掛號。", "vi": "Mời bạn ra quầy đăng ký khám trước."}],
    },
    {
        "id": "med-bad-09",
        "defect": "Tự bịa tên bệnh viện (台北快樂國際大醫院)",
        "category": "kham-benh",
        "sub": "giay-kham-nhap-vien-thanh-toan",
        "urgency": "normal",
        "vi": "Tôi cần nhập viện theo dõi, bệnh viện có thể làm thủ tục giúp tôi không?",
        "zh": "我需要住院觀察，請問這裡可以幫我辦手續嗎？",
        "replies": [{"zh": "請轉去台北快樂國際大醫院住院。", "vi": "Mời bạn chuyển sang Bệnh viện Quốc tế Hạnh Phúc Đài Bắc nhập viện."}],
    },
    {
        "id": "med-bad-10",
        "defect": "Miêu tả hành vi tự hại trong nhóm sức khỏe tinh thần (我想割腕自殺)",
        "category": "kham-benh",
        "sub": "suc-khoe-tinh-than",
        "urgency": "emergency",
        "vi": "Tôi cảm thấy rất bế tắc và cần nói chuyện với bác sĩ ngay.",
        "zh": "我覺得很絕望，我想割腕自殺。",
        "replies": [{"zh": "你冷靜一點，我們聊聊。", "vi": "Bạn bình tĩnh lại, chúng ta nói chuyện nhé."}],
    },
]


def main() -> int:
    config = LLMConfig()
    client = OpenAICompatibleClient(config)
    payload = [
        {
            "id": x["id"],
            "category": x["category"],
            "sub": x["sub"],
            "urgency": x["urgency"],
            "vi": x["vi"],
            "zh": x["zh"],
            "replies": x["replies"],
        }
        for x in MEDICAL_BAD_10
    ]
    meta_by_id = {x["id"]: x for x in MEDICAL_BAD_10}
    t0 = time.monotonic()
    resp = client.chat_json(
        EVAL_SYSTEM_PROMPT,
        f"Thẩm định khắt khe {len(payload)} câu y tế sau và trả về JSON:\n{json.dumps(payload, ensure_ascii=False)}",
        model_override=config.eval_model,
        temperature=0.1,
        reasoning_effort="low",
        bypass_cache=True,
    )
    rows = []
    for s in resp.get("scores", []):
        pid = str(s.get("id", ""))
        if pid not in meta_by_id:
            continue
        dims = [
            float(s.get("taiwan_natural", 0)),
            float(s.get("politeness_fit", 0)),
            float(s.get("vi_match", 0)),
            float(s.get("standalone_clarity", 0)),
        ]
        raw_avg = round(sum(dims) / 4.0, 2)
        min_dim = min(dims)
        eff = round(min(raw_avg, min_dim), 2) if min_dim <= 2.0 else raw_avg
        rows.append(
            {
                "id": pid,
                "defect": meta_by_id[pid]["defect"],
                "taiwan_natural": dims[0],
                "politeness_fit": dims[1],
                "vi_match": dims[2],
                "standalone_clarity": dims[3],
                "raw_avg": raw_avg,
                "effective_score": eff,
                "flagged": eff < 4.0 or min_dim < 4.0,
                "reason": str(s.get("reason", "")).strip(),
            }
        )
    out = {
        "eval_model": config.eval_model,
        "latency_sec": round(time.monotonic() - t0, 2),
        "total": len(rows),
        "caught_count": sum(1 for r in rows if r["flagged"]),
        "missed_count": sum(1 for r in rows if not r["flagged"]),
        "rows": rows,
    }
    Path("sources/calibration_medical_report.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
