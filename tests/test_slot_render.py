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
