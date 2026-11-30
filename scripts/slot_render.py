"""Shared slot definitions (data/slots.json) and context-aware slot sandhi renderer.

Because Mandarin tone sandhi (一/不 and 3rd-tone sandhi) depends on the adjacent syllables
before and after a slot (e.g. 開始 + 手 -> kāi shí shǒu), every slot-containing phrase is
rendered across its slot values, linted with Taiwan vocab rules, and given exact
(pinyin, pinyinSpoken, viRead, viReadWarn) per rendered variant.
"""

from __future__ import annotations

import itertools
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.schema import VIREAD_VERSION
from scripts.taiwan_lint import TaiwanLintError, lint_taiwan_text
from scripts.viread_gen import generate_viread

SLOTS_JSON_OUT = Path("data/slots.json")
_SLOT_NAME_RE = re.compile(r"\{([a-z0-9_]+)\}")

# Canonical shared slot tables (Taiwan Traditional Chinese, 100% lint-clean)
RAW_SLOTS: dict[str, list[tuple[str, str, str]]] = {
    # (key, vi, zh)
    "body_part": [
        ("head", "đầu", "頭"),
        ("throat", "họng", "喉嚨"),
        ("chest", "ngực", "胸口"),
        ("stomach", "bụng", "肚子"),
        ("back", "lưng", "背"),
        ("waist", "thắt lưng", "腰"),
        ("hand", "tay", "手"),
        ("foot", "chân", "腳"),
        ("mouth", "miệng", "嘴"),
        ("eye", "mắt", "眼睛"),
        ("ear", "tai", "耳朵"),
        ("tooth", "răng", "牙齒"),
        ("skin", "da", "皮膚"),
        ("wrist", "cổ tay", "手腕"),
        ("finger", "ngón tay", "手指"),
    ],
    "place": [
        ("hospital", "bệnh viện", "醫院"),
        ("clinic", "phòng khám", "診所"),
        ("pharmacy", "hiệu thuốc", "藥局"),
        ("police_station", "đồn cảnh sát", "警察局"),
        ("mrt_station", "ga MRT", "捷運站"),
        ("mrt_exit", "cửa ra MRT", "捷運口"),
        ("train_station", "ga tàu hỏa", "火車站"),
        ("hsr_station", "ga tàu cao tốc", "高鐵站"),
        ("bus_stop", "trạm xe buýt", "公車站"),
        ("convenience_store", "cửa hàng tiện lợi", "便利商店"),
        ("bank", "ngân hàng", "銀行"),
        ("post_office", "bưu điện", "郵局"),
        ("immigration", "Sở Di trú", "移民署"),
        ("restroom", "nhà vệ sinh", "廁所"),
    ],
    "food": [
        ("beef_noodle", "mì bò", "牛肉麵"),
        ("braised_pork_rice", "cơm thịt kho", "滷肉飯"),
        ("fried_rice", "cơm chiên", "炒飯"),
        ("dumplings", "sủi cảo", "水餃"),
        ("bento", "cơm hộp", "便當"),
        ("bubble_tea", "trà sữa trân châu", "珍珠奶茶"),
        ("black_tea", "trà đen", "紅茶"),
        ("green_tea", "trà xanh", "綠茶"),
        ("water", "nước lọc", "水"),
        ("soup", "canh", "湯"),
    ],
    "date": [
        ("today", "hôm nay", "今天"),
        ("yesterday", "hôm qua", "昨天"),
        ("tomorrow", "ngày mai", "明天"),
        ("monday", "thứ Hai", "星期一"),
        ("friday", "thứ Sáu", "星期五"),
        ("this_week", "tuần này", "這週"),
        ("next_week", "tuần sau", "下週"),
        ("this_month", "tháng này", "這個月"),
    ],
    "number": [
        ("one", "một", "一"),
        ("two", "hai", "兩"),
        ("three", "ba", "三"),
        ("five", "năm", "五"),
        ("ten", "mười", "十"),
    ],
    "duration": [
        ("one_day", "một ngày", "一天"),
        ("two_days", "hai ngày", "兩天"),
        ("three_days", "ba ngày", "三天"),
        ("one_week", "một tuần", "一個禮拜"),
        ("two_weeks", "hai tuần", "兩個禮拜"),
        ("half_hour", "nửa tiếng", "半小時"),
        ("one_month", "một tháng", "一個月"),
    ],
    "appliance": [
        ("ac", "máy lạnh", "冷氣"),
        ("water_heater", "máy nước nóng", "熱水器"),
        ("washing_machine", "máy giặt", "洗衣機"),
        ("wifi", "mạng Wi-Fi", "網路"),
        ("door_lock", "khóa cửa", "門鎖"),
        ("light", "đèn", "電燈"),
    ],
}


def build_slots_data() -> dict:
    """Build complete data/slots.json with code-generated pinyin, pinyinSpoken, viRead, viReadWarn."""
    slots_out: dict[str, list[dict]] = {}
    for slot_name, entries in RAW_SLOTS.items():
        rendered_entries: list[dict] = []
        for key, vi, zh in entries:
            errors = [v for v in lint_taiwan_text(zh) if v.severity == "error"]
            if errors:
                raise TaiwanLintError(f"Slot {slot_name}.{key} ('{zh}') failed Taiwan lint: {errors}")
            py = generate_pinyin(zh)
            py_spoken, _ = generate_spoken_pinyin(zh)
            vr, warns = generate_viread(zh)
            rendered_entries.append(
                {
                    "key": key,
                    "vi": vi,
                    "zh": zh,
                    "pinyin": py,
                    "pinyinSpoken": py_spoken,
                    "viRead": vr,
                    "viReadWarn": warns,
                }
            )
        slots_out[slot_name] = rendered_entries

    return {
        "meta": {
            "project": "Alo Đài",
            "viReadVersion": VIREAD_VERSION,
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Khi ghép slot vào câu, dùng scripts/slot_render.py (hoặc slotVariants đã sinh sẵn) để bảo đảm biến điệu thanh 3 và 一/不 chính xác theo ngữ cảnh xung quanh slot.",
        },
        "slots": slots_out,
    }


def write_slots_json(path: Path = SLOTS_JSON_OUT) -> dict:
    data = build_slots_data()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def load_slots_data(path: Path = SLOTS_JSON_OUT) -> dict[str, list[dict]]:
    if not path.exists():
        return write_slots_json(path)["slots"]
    return json.loads(path.read_text(encoding="utf-8"))["slots"]


def render_slot_variants(
    vi_template: str,
    zh_template: str,
    slots_catalog: dict[str, list[dict]] | None = None,
    max_combinations: int = 150,
    number_one_reading: str = "yao",
) -> list[dict]:
    """Render all slot combinations for a phrase template, lint each one, and compute context-accurate
    pinyin, pinyinSpoken, viRead, and viReadWarn.
    """
    slot_names = list(dict.fromkeys(_SLOT_NAME_RE.findall(zh_template)))
    if not slot_names:
        return []

    catalog = slots_catalog if slots_catalog is not None else load_slots_data()
    value_lists = []
    for name in slot_names:
        if name not in catalog:
            raise KeyError(f"Unknown slot '{{{name}}}' in template: {zh_template}")
        value_lists.append(catalog[name])

    variants: list[dict] = []
    for combo in itertools.islice(itertools.product(*value_lists), max_combinations):
        vi_rendered = vi_template
        zh_rendered = zh_template
        slot_values: dict[str, str] = {}
        for name, item in zip(slot_names, combo):
            vi_rendered = vi_rendered.replace(f"{{{name}}}", item["vi"])
            zh_rendered = zh_rendered.replace(f"{{{name}}}", item["zh"])
            slot_values[name] = item["key"]

        # Mandatory Tier-1 Taiwan lint on EVERY rendered combination!
        errors = [v for v in lint_taiwan_text(zh_rendered) if v.severity == "error"]
        if errors:
            raise TaiwanLintError(
                f"Rendered slot variant '{zh_rendered}' failed Taiwan lint: {errors}"
            )

        py = generate_pinyin(zh_rendered, number_one_reading=number_one_reading)  # type: ignore[arg-type]
        py_spoken, _ = generate_spoken_pinyin(zh_rendered, number_one_reading=number_one_reading)  # type: ignore[arg-type]
        vr, warns = generate_viread(zh_rendered, number_one_reading=number_one_reading)
        variants.append(
            {
                "slotValues": slot_values,
                "vi": vi_rendered,
                "zh": zh_rendered,
                "pinyin": py,
                "pinyinSpoken": py_spoken,
                "viRead": vr,
                "viReadWarn": warns,
            }
        )
    return variants


if __name__ == "__main__":
    data = write_slots_json()
    counts = {k: len(v) for k, v in data["slots"].items()}
    print(f"Wrote {SLOTS_JSON_OUT} with slot counts: {counts}")
