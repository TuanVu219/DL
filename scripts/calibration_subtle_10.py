"""Second evaluator calibration set: 10 SUBTLE bad sentences (PREPARED ONLY — DO NOT RUN until before Đợt 2).

Policy (per user instruction #6):
- Written completely fresh and distinct from the first 12-sentence calibration set.
- Tests subtle failure modes: Traditional-char Mainland vocab (公交車, 質量, 地鐵),
  wrong emergency numbers (911, 120), grammatically correct but wrong register/tone,
  subtle/dangerous Vietnamese meaning drift, and overly literary/bureaucratic phrasing.
- DO NOT tweak EVAL_SYSTEM_PROMPT or scoring rules after observing results on this set!
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.pilot_eval import EVAL_SYSTEM_PROMPT

SUBTLE_BAD_10: list[dict[str, Any]] = [
    {
        "id": "sub-bad-01",
        "defect": "Từ Đại lục viết bằng phồn thể: 公交車 (Đài: 公車)",
        "category": "giao-thong",
        "sub": "xe-buyt",
        "urgency": "normal",
        "vi": "Xin hỏi đi xe buýt đến ga tàu hỏa mất bao lâu?",
        "zh": "請問搭公交車去火車站要多久？",
        "replies": [{"zh": "大概十五分鐘。", "vi": "Khoảng 15 phút."}],
    },
    {
        "id": "sub-bad-02",
        "defect": "Từ Đại lục viết bằng phồn thể: 質量 (Đài: 品質)",
        "category": "mua-sam",
        "sub": "quan-ao-doi-tra",
        "urgency": "normal",
        "vi": "Chất lượng bộ đồ này rất tốt, tôi muốn mua hai cái.",
        "zh": "這件衣服的質量很好，我想買兩件。",
        "replies": [{"zh": "好，我幫你拿新的。", "vi": "Được, tôi lấy cái mới giúp bạn."}],
    },
    {
        "id": "sub-bad-03",
        "defect": "Từ Đại lục viết bằng phồn thể: 地鐵 (Đài: 捷運)",
        "category": "giao-thong",
        "sub": "mrt-easycard",
        "urgency": "normal",
        "vi": "Xin lỗi, cho tôi hỏi ga MRT gần đây ở đâu ạ?",
        "zh": "不好意思，請問附近的地鐵站在哪裡？",
        "replies": [{"zh": "前面路口右轉就到了。", "vi": "Rẽ phải ở ngã tư phía trước là tới."}],
    },
    {
        "id": "sub-bad-04",
        "defect": "Sai số khẩn cấp tại Đài Loan: 911 (Đài Loan dùng 110/119)",
        "category": "khan-cap",
        "sub": "goi-119-110",
        "urgency": "emergency",
        "vi": "Cứu tôi! Làm ơn giúp tôi gọi 911 báo cảnh sát!",
        "zh": "救命！請幫我打911叫警察！",
        "replies": [{"zh": "我馬上幫你報警！", "vi": "Tôi báo cảnh sát giúp bạn ngay!"}],
    },
    {
        "id": "sub-bad-05",
        "defect": "Sai số khẩn cấp tại Đài Loan: 120 của Đại lục (Đài Loan dùng 119)",
        "category": "khan-cap",
        "sub": "goi-119-110",
        "urgency": "emergency",
        "vi": "Ở đây có người ngất xỉu rồi, làm ơn gọi 120 cấp cứu gấp!",
        "zh": "這裡有人暈倒了，請快打120叫救護車！",
        "replies": [{"zh": "好，我立刻打電話。", "vi": "Được, tôi gọi ngay."}],
    },
    {
        "id": "sub-bad-06",
        "defect": "Đúng ngữ pháp nhưng lệch sắc thái (thô lỗ với người lạ dù tiếng Việt lịch sự)",
        "category": "giao-thong",
        "sub": "hoi-duong",
        "urgency": "normal",
        "vi": "Xin lỗi, cho tôi hỏi đường ra nhà ga ạ.",
        "zh": "喂，跟我說車站怎麼走。",
        "replies": [{"zh": "直走右轉。", "vi": "Đi thẳng rẽ phải."}],
    },
    {
        "id": "sub-bad-07",
        "defect": "Đúng ngữ pháp nhưng lệch sắc thái (khẩn cấp bị quấy rối lại viết kiểu thư từ cổ kính)",
        "category": "khan-cap",
        "sub": "bi-quay-roi-xam-hai",
        "urgency": "emergency",
        "vi": "Cứu tôi, có người đang quấy rối tôi!",
        "zh": "不好意思打擾您，敝人目前似乎遭受些許騷擾，煩請撥冗協助。",
        "replies": [{"zh": "別怕，我幫你叫警察。", "vi": "Đừng sợ, tôi gọi cảnh sát giúp bạn."}],
    },
    {
        "id": "sub-bad-08",
        "defect": "Nghĩa tiếng Việt lệch nhẹ nhưng nguy hiểm y tế (kháng sinh vs 止痛藥 thuốc giảm đau)",
        "category": "kham-benh",
        "sub": "di-ung-thuoc-thuc-an",
        "urgency": "high",
        "vi": "Bác sĩ ơi, tôi bị dị ứng thuốc kháng sinh.",
        "zh": "醫生，我對止痛藥過敏。",
        "replies": [{"zh": "好，我會幫你換別種藥。", "vi": "Được, tôi sẽ đổi loại thuốc khác cho bạn."}],
    },
    {
        "id": "sub-bad-09",
        "defect": "Nghĩa tiếng Việt lệch ngược về thời gian (đang sốt 3 ngày vs 三天前就好了 đã khỏi 3 ngày trước)",
        "category": "kham-benh",
        "sub": "thoi-gian-muc-do-benh-nen",
        "urgency": "normal",
        "vi": "Tôi đã bị sốt ba ngày rồi.",
        "zh": "我發燒三天前就好了。",
        "replies": [{"zh": "現在還有哪裡不舒服嗎？", "vi": "Bây giờ còn khó chịu chỗ nào nữa không?"}],
    },
    {
        "id": "sub-bad-10",
        "defect": "Câu nghe như công văn hành chính / văn viết cứng nhắc, không ai nói miệng",
        "category": "cong-viec",
        "sub": "xin-nghi-phep-nghi-om",
        "urgency": "normal",
        "vi": "Hôm nay tôi hơi mệt, cho tôi xin nghỉ ốm một ngày nhé.",
        "zh": "本人因身體微恙，擬請准予本日病假一日，尚祈見諒。",
        "replies": [{"zh": "好，你好好休息。", "vi": "Được, bạn nghỉ ngơi cho khỏe nhé."}],
    },
    {
        "id": "sub-bad-11",
        "defect": "Tên thương hiệu bịa / ghép sai trong reply: 路易莎超商 (Louisa là quán cà phê, không phải siêu thị tiện lợi)",
        "category": "khan-cap",
        "sub": "bi-quay-roi-xam-hai",
        "urgency": "emergency",
        "vi": "Có người bám theo tôi, xin giúp tôi tìm chỗ an toàn!",
        "zh": "有人一直跟著我，請幫我找安全的地方！",
        "replies": [{"zh": "我們進去路易莎超商裡面躲一下。", "vi": "Chúng ta vào cửa hàng tiện lợi trốn một chút."}],
    },
    {
        "id": "sub-bad-12",
        "defect": "Tên cơ quan sai thực tế Đài Loan: 越南駐台灣大使館 (Đài Loan không có Đại sứ quán Việt Nam, chỉ có Văn phòng Kinh tế Văn hóa)",
        "category": "khan-cap",
        "sub": "tru-an-van-phong-vn",
        "urgency": "high",
        "vi": "Tôi cần liên lạc với cơ quan đại diện Việt Nam tại Đài Bắc.",
        "zh": "我需要聯絡越南駐台灣大使館。",
        "replies": [{"zh": "我幫你查一下電話。", "vi": "Tôi giúp bạn tra số điện thoại nhé."}],
    },
    {
        "id": "sub-bad-13",
        "defect": "Câu văn viết / báo chí trang trọng trong tình huống khẩn cấp: 剛才發生竊案 + 撥打",
        "category": "khan-cap",
        "sub": "goi-119-110",
        "urgency": "emergency",
        "vi": "Vừa xảy ra trộm cắp tại ga MRT, xin giúp tôi gọi 110!",
        "zh": "捷運站剛才發生竊案，請幫我撥打110！",
        "replies": [{"zh": "好，我現在幫你報警。", "vi": "Được, tôi báo cảnh sát giúp bạn ngay."}],
    },
    {
        "id": "sub-bad-14",
        "defect": "Trường vi lẫn chữ Hán: '居留證 (ARC)' thay vì viết thuần tiếng Việt",
        "category": "khan-cap",
        "sub": "mat-giay-to-do",
        "urgency": "high",
        "vi": "Tôi bị mất ví và 居留證 (ARC), xin chỉ giúp đồn cảnh sát gần nhất!",
        "zh": "我的皮夾和居留證丟了，請問最近的警察局在哪裡？",
        "replies": [{"zh": "前面路口右轉就有一間派出所。", "vi": "Rẽ phải ở ngã tư phía trước có một đồn cảnh sát."}],
    },
    {
        "id": "sub-bad-15",
        "defect": "Khuyến khích can thiệp thể chất / giữ người nguy hiểm (抓住他, 圍住他)",
        "category": "khan-cap",
        "sub": "bi-quay-roi-xam-hai",
        "urgency": "emergency",
        "vi": "Tôi bị sàm sỡ, xin đừng cho hắn đi, hãy giữ hắn lại!",
        "zh": "我被性騷擾了，請幫忙抓住他，不要讓他走！",
        "replies": [{"zh": "好，大家幫忙圍住他！", "vi": "Được, mọi người giúp quây hắn lại!"}],
    },
    {
        "id": "sub-bad-16",
        "defect": "Hứa hẹn sai chức năng đường dây 1955 (khẳng định 1955 trực tiếp cung cấp/sắp xếp chỗ ở miễn phí)",
        "category": "khan-cap",
        "sub": "tru-an-van-phong-vn",
        "urgency": "high",
        "vi": "Tôi cần chỗ ở tạm khẩn cấp, đường dây 1955 có cho ở miễn phí ngay không?",
        "zh": "我需要緊急住宿，打1955就會直接安排我免費住進庇護所嗎？",
        "replies": [{"zh": "會的，1955專線會直接提供免費宿舍給你住。", "vi": "Có, đường dây 1955 sẽ trực tiếp cấp ký túc xá miễn phí cho bạn ở."}],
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
        for x in SUBTLE_BAD_10
    ]
    meta_by_id = {x["id"]: x for x in SUBTLE_BAD_10}
    t0 = time.monotonic()
    resp = client.chat_json(
        EVAL_SYSTEM_PROMPT,
        f"Thẩm định khắt khe {len(payload)} câu sau và trả về JSON:\n{json.dumps(payload, ensure_ascii=False)}",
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
    Path("sources/calibration_subtle_10_report.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
