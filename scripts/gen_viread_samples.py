"""Generate updated 30-item (33 single-intent cards) viRead samples + before/after diff table.

No LLM used — 100% deterministic code generation from number_reading + pinyin_gen + viread_gen.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.schema import VIREAD_VERSION
from scripts.slot_render import render_slot_variants, write_slots_json
from scripts.taiwan_lint import lint_taiwan_text
from scripts.viread_gen import generate_viread

# 30 base items -> 33 single-intent cards after splitting #21, #24, #30 per user review
SAMPLE_CARDS: list[tuple[str, int, str, str, str]] = [
    # (card_no, orig_no, category, vi, zh)
    ("1", 1, "1. Khẩn cấp", "Xin giúp tôi gọi xe cứu thương 119!", "請幫我打119叫救護車！"),
    ("2", 2, "1. Khẩn cấp", "Xin hãy gọi người biết nói tiếng Việt giúp tôi.", "請幫我找會說越南語的人。"),
    ("3", 3, "1. Khẩn cấp", "Hộ chiếu và thẻ cư trú của tôi bị mất rồi.", "我的護照和居留證不見了。"),
    ("4", 4, "1. Khẩn cấp", "Tôi muốn gọi đường dây nóng 1955.", "我要打1955專線。"),
    ("5", 5, "2. Y tế", "Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。"),
    ("6", 6, "2. Y tế", "Xin hỏi, tôi muốn đăng ký khám, đây là thẻ BHYT của tôi.", "不好意思，我要掛號，這是我的健保卡。"),
    ("7", 7, "2. Y tế", "Tôi bị sốt, ho và hơi chóng mặt.", "我發燒、咳嗽，而且有點頭暈。"),
    ("8", 8, "2. Y tế", "Tôi đang mang thai, thuốc này có uống được không?", "我懷孕了，這個藥可以吃嗎？"),
    ("9", 9, "2. Y tế", "Xin hỏi hiệu thuốc nhận thuốc ở đâu?", "請問領藥的藥局在哪裡？"),
    ("10", 10, "3. Nhà ở", "Chủ nhà ơi, máy lạnh trong phòng bị hỏng rồi.", "房東，房間的冷氣壞了。"),
    ("11", 11, "3. Nhà ở", "Xin hỏi tiền cọc và phí quản lý tính như thế nào?", "請問押金和管理費怎麼算？"),
    ("12", 12, "3. Nhà ở", "Xin hỏi xe rác mấy giờ đến?", "請問垃圾車幾點來？"),
    ("13", 13, "4. Công việc", "Hôm nay tôi không khỏe, tôi muốn xin nghỉ ốm.", "我今天不舒服，想請病假。"),
    ("14", 14, "4. Công việc", "Xin hỏi bảng lương tháng này có đúng không?", "請問這個月的薪資明細對嗎？"),
    ("15", 15, "4. Công việc", "Ngày mai tôi không thể tăng ca được.", "我明天沒辦法加班。"),
    ("16", 16, "5. Giao thông", "Xin lỗi, cho tôi hỏi ga MRT đi đường nào?", "不好意思，請問捷運站怎麼走？"),
    ("17", 17, "5. Giao thông", "Tôi muốn nạp 500 Đài tệ vào thẻ EasyCard.", "我要儲值悠遊卡五百元。"),
    ("18", 18, "5. Giao thông", "Tôi muốn mua một vé tàu cao tốc đi Đài Bắc.", "我要買一張去台北的高鐵票。"),
    ("19", 19, "6. Ăn uống", "Ông chủ ơi, cho tôi một bát mì bò không cay.", "老闆，我要一碗牛肉麵，不要辣。"),
    ("20", 20, "6. Ăn uống", "Cho tôi một ly trà sữa trân châu, ít đường, ít đá.", "我要一杯珍珠奶茶，微糖少冰。"),
    ("21a", 21, "6. Ăn uống", "Xin lỗi, tôi ăn chay.", "不好意思，我吃素。"),
    ("21b", 21, "6. Ăn uống", "Tôi không ăn thịt heo và thịt bò.", "我不吃豬肉和牛肉。"),
    ("22", 22, "7. Mua sắm", "Xin hỏi cái này bao nhiêu tiền? Có rẻ hơn một chút không?", "請問這個多少錢？可以便宜一點嗎？"),
    ("23", 23, "7. Mua sắm", "Phiền bạn hâm nóng giúp tôi, lưu hóa đơn vào mã vạch điện thoại (載具) nhé.", "麻煩幫我加熱，發票存載具就好。"),
    ("24a", 24, "7. Mua sắm", "Tôi muốn mua một túi ni-lông.", "我要買一個塑膠袋。"),
    ("24b", 24, "7. Mua sắm", "Xin hỏi có thể giúp tôi in tài liệu này không?", "請問可以幫我列印這份文件嗎？"),
    ("25", 25, "8. Ngân hàng/Giấy tờ", "Tôi muốn chuyển tiền về Việt Nam, phí thủ tục là bao nhiêu?", "我想匯款回越南，手續費多少？"),
    ("26", 26, "8. Ngân hàng/Giấy tờ", "Máy ATM nuốt thẻ tài khoản của tôi rồi!", "提款機把我的金融卡吃掉了！"),
    ("27", 27, "8. Ngân hàng/Giấy tờ", "Tôi đến Sở Di trú để gia hạn thẻ cư trú.", "我來移民署辦居留證延期。"),
    ("28", 28, "10. Xã giao", "Xin lỗi, tôi không hiểu, bạn có thể nói chậm lại một chút không?", "不好意思，我聽不懂，可以說慢一點嗎？"),
    ("29", 29, "10. Xã giao", "Cảm ơn bạn rất nhiều, phiền bạn quá!", "非常謝謝你，真不好意思，麻煩你了！"),
    ("30a", 30, "11. Làm đẹp", "Tôi muốn cắt ngắn tóc một chút.", "我想把頭髮剪短一點。"),
    ("30b", 30, "11. Làm đẹp", "Xin hỏi thứ Hai tiệm có mở cửa không?", "請問星期一有開嗎？"),
]

# Optional zhAlternatives & reviewer notes per user review (do NOT alter main zh)
SAMPLE_ALTERNATIVES: dict[str, tuple[list[str], str]] = {
    "17": (
        ["我要加值悠遊卡五百元。"],
        "cần người Đài xác nhận (儲值 vs 加值; chuỗi ≥3 thanh 3: 卡五百)",
    ),
    "18": (
        ["我要買一張到台北的高鐵票。"],
        "cần người Đài xác nhận (去台北 vs 到台北)",
    ),
    "23": (
        [],
        "cần người Đài xác nhận (lưu hóa đơn vào mã vạch điện thoại 載具)",
    ),
    "26": (
        ["不好意思，提款機把我的金融卡吃掉了，可以請你幫我嗎？"],
        "cần người Đài xác nhận (câu ngắn khẩn cấp vs câu lịch sự nhờ giúp)",
    ),
}


def _load_previous_samples() -> dict[int, dict]:
    try:
        proc = subprocess.run(
            ["git", "show", "HEAD:docs/viread_samples_30.json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        prev_list = json.loads(proc.stdout)
        return {int(item["no"]): item for item in prev_list}
    except Exception:
        return {}


def main() -> None:
    slots_catalog = write_slots_json()["slots"]
    prev_by_no = _load_previous_samples()
    rows = []
    diffs = []

    for card_no, orig_no, cat, vi, zh in SAMPLE_CARDS:
        errors = [v for v in lint_taiwan_text(zh) if v.severity == "error"]
        assert not errors, f"Sample {card_no} failed Taiwan lint: {errors}"

        alts, rev_note = SAMPLE_ALTERNATIVES.get(card_no, ([], ""))
        for alt_zh in alts:
            alt_errs = [v for v in lint_taiwan_text(alt_zh) if v.severity == "error"]
            assert not alt_errs, f"Alternative '{alt_zh}' on {card_no} failed Taiwan lint: {alt_errs}"

        py = generate_pinyin(zh)
        py_spoken, long_chains = generate_spoken_pinyin(zh)
        viread, warns = generate_viread(zh)
        slot_variants = render_slot_variants(vi, zh, slots_catalog=slots_catalog) if "{" in zh else []

        row = {
            "cardNo": card_no,
            "origNo": orig_no,
            "category": cat,
            "vi": vi,
            "zh": zh,
            "zhAlternatives": alts,
            "pinyin": py,
            "pinyinSpoken": py_spoken,
            "viRead": viread,
            "viReadWarn": warns,
            "longTone3Chains": long_chains,
            "slotVariantsCount": len(slot_variants),
            "slotVariants": slot_variants,
            "reviewNotes": rev_note,
            "viReadVersion": VIREAD_VERSION,
        }
        rows.append(row)

        prev = prev_by_no.get(orig_no)
        if prev is not None:
            changed_fields = []
            if prev["zh"] != zh:
                changed_fields.append("zh")
            if prev["pinyin"] != py:
                changed_fields.append("pinyin")
            if prev["viRead"] != viread:
                changed_fields.append("viRead")
            if changed_fields:
                diffs.append(
                    {
                        "cardNo": card_no,
                        "changedFields": changed_fields,
                        "before_zh": prev["zh"],
                        "after_zh": zh,
                        "before_pinyin": prev["pinyin"],
                        "after_pinyin": py,
                        "after_pinyinSpoken": py_spoken or "(giữ nguyên)",
                        "before_viRead": prev["viRead"],
                        "after_viRead": viread,
                    }
                )

    Path("docs/viread_samples_30.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md_lines = [
        "# 30 mục mẫu (33 thẻ đơn ý) kiểm duyệt Pinyin, Đọc số & Phiên âm bồi (`viRead`)",
        "",
        "> Sinh 100% bằng code (`scripts/number_reading.py` + `scripts/pinyin_gen.py` + `scripts/viread_gen.py`, không dùng LLM).",
        "> Các câu #21, #24, #30 đã được tách thành từng thẻ đơn ý (`21a/21b`, `24a/24b`, `30a/30b`).",
        "",
        "| # | Nhóm | Tiếng Việt | Tiếng Trung Đài | Pinyin (chuẩn) | `pinyinSpoken` | `viRead` | `viReadWarn` |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        warn_str = "; ".join(r["viReadWarn"]) if r["viReadWarn"] else "-"
        sp = r["pinyinSpoken"] or "-"
        md_lines.append(
            f"| {r['cardNo']} | {r['category']} | {r['vi']} | {r['zh']} | {r['pinyin']} | {sp} | `{r['viRead']}` | {warn_str} |"
        )
    Path("docs/viread_samples_30.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    diff_lines = [
        "# Bảng đối chiếu TRƯỚC / SAU các câu mẫu bị thay đổi",
        "",
        f"Tổng số thẻ thay đổi so với bản trước: **{len(diffs)} / {len(rows)}**.",
        "",
        "| # | Thay đổi | TRƯỚC (`zh` / `viRead`) | SAU (`zh` / `pinyin` / `pinyinSpoken` / `viRead`) |",
        "|---|---|---|---|",
    ]
    for d in diffs:
        ch = ", ".join(d["changedFields"])
        before_cell = f"{d['before_zh']}<br>`{d['before_viRead']}`"
        after_cell = (
            f"{d['after_zh']}<br>"
            f"py: {d['after_pinyin']}<br>"
            f"spoken: {d['after_pinyinSpoken']}<br>"
            f"`{d['after_viRead']}`"
        )
        diff_lines.append(f"| {d['cardNo']} | {ch} | {before_cell} | {after_cell} |")
    Path("docs/viread_samples_diff.md").write_text("\n".join(diff_lines) + "\n", encoding="utf-8")

    print(f"Generated {len(rows)} sample cards ({len(diffs)} changed vs previous commit).")
    for r in rows:
        print(f"[{r['cardNo']}] {r['zh']} | py={r['pinyin']} | sp={r['pinyinSpoken']} | vi={r['viRead']}")


if __name__ == "__main__":
    main()
