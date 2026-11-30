"""Generate 30 diverse viRead sample sentences (NO LLM) for user approval of pronunciation_rules.md."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin
from scripts.taiwan_lint import lint_taiwan_text
from scripts.viread_gen import generate_viread

SAMPLE_30: list[tuple[str, str, str]] = [
    # (Nhóm, Tiếng Việt, Tiếng Trung phồn thể Đài Loan)
    ("1. Khẩn cấp", "Xin giúp tôi gọi xe cứu thương 119!", "請幫我打119叫救護車！"),
    ("1. Khẩn cấp", "Xin hãy gọi người biết nói tiếng Việt giúp tôi.", "請幫我找會說越南語的人。"),
    ("1. Khẩn cấp", "Hộ chiếu và thẻ cư trú của tôi bị mất rồi.", "我的護照和居留證不見了。"),
    ("1. Khẩn cấp", "Tôi muốn gọi đường dây nóng 1955.", "我要打1955專線。"),
    ("2. Y tế", "Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。"),
    ("2. Y tế", "Xin hỏi, tôi muốn đăng ký khám, đây là thẻ BHYT của tôi.", "不好意思，我要掛號，這是我的健保卡。"),
    ("2. Y tế", "Tôi bị sốt, ho và hơi chóng mặt.", "我發燒、咳嗽，而且有點頭暈。"),
    ("2. Y tế", "Tôi đang mang thai, thuốc này có uống được không?", "我懷孕了，這個藥可以吃嗎？"),
    ("2. Y tế", "Xin hỏi hiệu thuốc nhận thuốc ở đâu?", "請問領藥的藥局在哪裡？"),
    ("3. Nhà ở", "Chủ nhà ơi, máy lạnh trong phòng bị hỏng rồi.", "房東，房間的冷氣壞了。"),
    ("3. Nhà ở", "Xin hỏi tiền cọc và phí quản lý tính như thế nào?", "請問押金和管理費怎麼算？"),
    ("3. Nhà ở", "Xin hỏi xe rác mấy giờ đến?", "請問垃圾車幾點來？"),
    ("4. Công việc", "Hôm nay tôi không khỏe, tôi muốn xin nghỉ ốm.", "我今天不舒服，想請病假。"),
    ("4. Công việc", "Xin hỏi bảng lương tháng này có đúng không?", "請問這個月的薪水明細對嗎？"),
    ("4. Công việc", "Ngày mai tôi không thể tăng ca được.", "我明天沒辦法加班。"),
    ("5. Giao thông", "Xin lỗi, cho tôi hỏi ga MRT đi đường nào?", "不好意思，請問捷運站怎麼走？"),
    ("5. Giao thông", "Tôi muốn nạp 500 Đài tệ vào thẻ EasyCard.", "我要用悠遊卡儲值五百元。"),
    ("5. Giao thông", "Tôi muốn mua một vé tàu cao tốc đi Đài Bắc.", "我要買一張去台北的高鐵票。"),
    ("6. Ăn uống", "Ông chủ ơi, cho tôi một bát mì bò không cay.", "老闆，我要一碗牛肉麵，不要辣。"),
    ("6. Ăn uống", "Cho tôi một ly trà sữa trân châu, ít đường, ít đá.", "我要一杯珍珠奶茶，微糖少冰。"),
    ("6. Ăn uống", "Tôi ăn chay, không ăn thịt heo và thịt bò.", "我吃素，不吃豬肉和牛肉。"),
    ("7. Mua sắm", "Xin hỏi cái này bao nhiêu tiền? Có rẻ hơn một chút không?", "請問這個多少錢？可以便宜一點嗎？"),
    ("7. Mua sắm", "Phiền bạn hâm nóng giúp tôi, hóa đơn lưu vào mã vạch nhé.", "麻煩幫我加熱，發票存載具就好。"),
    ("7. Mua sắm", "Tôi muốn mua một túi ni-lông và in tài liệu này.", "我要買一個塑膠袋，還要列印這份文件。"),
    ("8. Ngân hàng/Giấy tờ", "Tôi muốn chuyển tiền về Việt Nam, phí thủ tục là bao nhiêu?", "我想匯款回越南，手續費多少？"),
    ("8. Ngân hàng/Giấy tờ", "Máy ATM nuốt thẻ tài khoản của tôi rồi!", "提款機把我的金融卡吃掉了！"),
    ("8. Ngân hàng/Giấy tờ", "Tôi đến Sở Di trú để gia hạn thẻ cư trú.", "我來移民署辦居留證延期。"),
    ("10. Xã giao", "Xin lỗi, tôi không hiểu, bạn có thể nói chậm lại một chút không?", "不好意思，我聽不懂，可以說慢一點嗎？"),
    ("10. Xã giao", "Cảm ơn bạn rất nhiều, phiền bạn quá!", "非常謝謝你，真不好意思，麻煩你了！"),
    ("11. Làm đẹp / Khác", "Tôi muốn cắt ngắn tóc một chút, thứ Hai có mở cửa không?", "我想把頭髮剪短一點，星期一有開嗎？"),
]


def main() -> None:
    rows = []
    for idx, (cat, vi, zh) in enumerate(SAMPLE_30, start=1):
        # Verify 0 Tier-1 lint errors on all 30 samples
        errors = [v for v in lint_taiwan_text(zh) if v.severity == "error"]
        assert not errors, f"Sample {idx} failed Taiwan lint: {errors}"
        py = generate_pinyin(zh)
        viread, warns = generate_viread(zh)
        rows.append(
            {
                "no": idx,
                "category": cat,
                "vi": vi,
                "zh": zh,
                "pinyin": py,
                "viRead": viread,
                "viReadWarn": warns,
            }
        )

    out_json = Path("docs/viread_samples_30.json")
    out_json.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # Also write readable markdown table
    md_lines = [
        "# 30 câu mẫu kiểm duyệt quy tắc Pinyin & Phiên âm bồi (`viRead`)",
        "",
        "> Sinh tự động hoàn toàn bằng code (`scripts/pinyin_gen.py` + `scripts/viread_gen.py`, không dùng LLM) để người dùng duyệt trước khi sinh hàng loạt ở Giai đoạn B/C.",
        "",
        "| # | Nhóm | Tiếng Việt | Tiếng Trung Đài | Pinyin | `viRead` | `viReadWarn` |",
        "|---:|---|---|---|---|---|---|",
    ]
    for r in rows:
        warn_str = "; ".join(r["viReadWarn"]) if r["viReadWarn"] else "-"
        md_lines.append(
            f"| {r['no']} | {r['category']} | {r['vi']} | {r['zh']} | {r['pinyin']} | `{r['viRead']}` | {warn_str} |"
        )
    Path("docs/viread_samples_30.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['no']:02d}. {r['zh']}  =>  {r['pinyin']}  =>  {r['viRead']}  | warn={r['viReadWarn']}")


if __name__ == "__main__":
    main()
