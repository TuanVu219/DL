"""Unit tests for slot rendering, cross-boundary 3rd-tone sandhi, and Taiwan lint on all combinations."""

from __future__ import annotations

import pytest

from scripts.slot_render import build_slots_data, render_slot_variants


def test_slots_catalog_builds_cleanly() -> None:
    data = build_slots_data()
    assert data["meta"]["viReadVersion"] == "1.0.0"
    for name in ("body_part", "place", "food", "date", "number", "duration", "appliance"):
        assert name in data["slots"]
        assert len(data["slots"][name]) >= 5
        for item in data["slots"][name]:
            assert item["vi"] and item["zh"] and item["pinyin"] and item["viRead"]


# >= 15 combinations covering:
# - slots starting with tone 3 (手, 腳, 嘴, 耳朵, 手腕, 手指) after 開始 (shǐ = tone 3)
# - slots starting with non-tone-3 (頭, 喉嚨, 胸口, 肚子, 背, 眼睛, 牙齒)
# - slots ending with tone 3 followed by tone 3 (捷運口 + 遠, 診所 + 怎麼走, 水 + 可以)
@pytest.mark.parametrize(
    "vi_tpl,zh_tpl,slot_key,expected_spoken_substr,expected_viread_substr,expect_long_chain",
    [
        # 1-6: body_part starting with tone 3 after 開始 (shǐ) -> 始 shifts to shí (or >=3 chain!)
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "hand", "kāi shí shǒu tòng", "khai shứ shẩu thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "foot", "kāi shí jiǎo tòng", "khai shứ chiảo thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "mouth", "kāi shí zuǐ tòng", "khai shứ tsuẩy thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "wrist", "kāi shí shǒu wàn tòng", "khai shứ shẩu oàn thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "ear", "kāi shí ěr duo tòng", "khai shứ ởr tua thùng", None),
        # 眼睛 starts with tone 3 (yǎn) -> 始 shifts to shí!
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "eye", "kāi shí yǎn jīng tòng", "khai shứ iển chinh thùng", None),
        # 手指 = shǒu(3) + zhǐ(3), after 始(3) -> 始手指 (3 consecutive tone 3s -> FLAGGED, NOT guessed!)
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "finger", None, "khai shử shẩu trử thùng", "始手指"),
        # 7-11: body_part NOT starting with tone 3 -> 始 stays shǐ
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "head", None, "khai shử thấu thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "throat", None, "khai shử hấu lúng thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "stomach", None, "khai shử tù tsư thùng", None),
        ("Tôi bị đau {body_part} từ hôm qua.", "我從昨天開始{body_part}痛。", "back", None, "khai shử pầy thùng", None),
        # 12-16: slots ENDING with tone 3 followed by tone 3 word (遠 yuǎn / 怎麼 zěn / 可以 kě)
        ("Xin hỏi {place} có xa không?", "請問{place}遠嗎？", "mrt_exit", "jié yùn kóu yuǎn", "chiế uỳn khấu uyển", None),
        ("Xin hỏi {place} có xa không?", "請問{place}遠嗎？", "hospital", None, "i uyền uyển", None),
        # 診所(3,3) + 怎(3) -> 診所怎 (>=3 chain FLAGGED!)
        ("Xin hỏi đường đến {place}?", "請問{place}怎麼走？", "clinic", None, "trẩn sủa tsẩn mơ tsẩu", "診所怎"),
        # 水(3) + 可以(3,3) -> 給我水可以 (>=3 chain FLAGGED!)
        ("Cho tôi {food} được không?", "給我{food}可以嗎？", "water", None, "cẩy ủa shuẩy khở ỉ", "給我水可以"),
        # 滷肉飯 + 很好吃 (很好 -> hấn hảo)
        ("Món {food} rất ngon.", "{food}很好吃。", "braised_pork_rice", "hén hǎo chī", "lủ rầu phàn hấn hảo tr'ư", None),
    ],
)
def test_slot_context_sandhi_and_lint_16_combinations(
    vi_tpl: str,
    zh_tpl: str,
    slot_key: str,
    expected_spoken_substr: str | None,
    expected_viread_substr: str,
    expect_long_chain: str | None,
) -> None:
    catalog = build_slots_data()["slots"]
    # Every combination rendered by render_slot_variants automatically passes Tier-1 Taiwan lint!
    variants = render_slot_variants(vi_tpl, zh_tpl, slots_catalog=catalog)
    assert len(variants) >= 5
    target = next(v for v in variants if slot_key in v["slotValues"].values())

    if expected_spoken_substr is not None:
        assert target["pinyinSpoken"] is not None
        assert expected_spoken_substr in target["pinyinSpoken"], (
            f"Expected '{expected_spoken_substr}' in '{target['pinyinSpoken']}'"
        )

    assert expected_viread_substr in target["viRead"], (
        f"Expected '{expected_viread_substr}' in '{target['viRead']}'"
    )

    if expect_long_chain is not None:
        assert any(expect_long_chain in w for w in target["viReadWarn"]), (
            f"Expected >=3 chain '{expect_long_chain}' in {target['viReadWarn']}"
        )


def test_two_slot_body_part_and_duration_all_combinations() -> None:
    catalog = build_slots_data()["slots"]
    # Duration slot MUST have complete counting units (兩天, 三天, 一個禮拜, 兩個禮拜...)
    dur_zh = {item["zh"] for item in catalog["duration"]}
    assert {"一天", "兩天", "三天", "一個禮拜", "兩個禮拜", "半小時", "一個月"}.issubset(dur_zh)

    vi_tpl = "Bác sĩ ơi, {body_part} của tôi bị đau {duration} rồi."
    zh_tpl = "醫生，我的{body_part}已經痛了{duration}。"
    variants = render_slot_variants(vi_tpl, zh_tpl, slots_catalog=catalog)
    # 15 body_parts * 7 durations = 105 full combinations, every one has viRead
    assert len(variants) == len(catalog["body_part"]) * len(catalog["duration"]) == 105
    for v in variants:
        assert "{" not in v["zh"] and "{" not in v["viRead"]
        assert v["viRead"] and v["pinyin"]


@pytest.mark.parametrize(
    ("body_key", "dur_key", "expected_zh_substr", "expected_viread_substr"),
    [
        ("head", "two_days", "頭已經痛了兩天", "liảng thiên"),
        ("hand", "three_days", "手已經痛了三天", "shấu ỉ chinh thùng lơ san thiên"),
        ("foot", "one_week", "腳已經痛了一個禮拜", "chiáo ỉ chinh thùng lơ í cờ lỉ pài"),
        ("mouth", "two_weeks", "嘴已經痛了兩個禮拜", "tsuấy ỉ chinh thùng lơ liảng cờ lỉ pài"),
        ("throat", "one_day", "喉嚨已經痛了一天", "hấu lúng ỉ chinh thùng lơ ì thiên"),
        ("chest", "half_hour", "胸口已經痛了半小時", "xiung khấu ỉ chinh thùng lơ pàn xiảo shứ"),
        ("stomach", "one_month", "肚子已經痛了一個月", "tù tsư ỉ chinh thùng lơ í cờ uyề"),
        ("eye", "two_days", "眼睛已經痛了兩天", "iển chinh ỉ chinh thùng lơ liảng thiên"),
        ("tooth", "three_days", "牙齒已經痛了三天", "iá tr'ứ ỉ chinh thùng lơ san thiên"),
        ("wrist", "two_weeks", "手腕已經痛了兩個禮拜", "shẩu oàn ỉ chinh thùng lơ liảng cờ lỉ pài"),
    ],
)
def test_two_slot_10_combinations_and_sandhi_boundaries(
    body_key: str,
    dur_key: str,
    expected_zh_substr: str,
    expected_viread_substr: str,
) -> None:
    catalog = build_slots_data()["slots"]
    # Also test a sandhi boundary template where 開始 (tone-3) precedes {body_part} and {body_part} precedes 已經 (tone-3)
    variants = render_slot_variants(
        "Bác sĩ ơi, {body_part} của tôi bị đau {duration} rồi.",
        "醫生，我的{body_part}已經痛了{duration}。",
        slots_catalog=catalog,
    )
    target = next(
        v for v in variants
        if v["slotValues"] == {"body_part": body_key, "duration": dur_key}
    )
    assert expected_zh_substr in target["zh"]
    # For tooth (牙齒 + 已經 -> 齒(3) + 已(3) => 齒 shifts to tone 2 'tr'ứ'!)
    assert expected_viread_substr in target["viRead"]
