"""Unit tests for Taiwan-aware pinyin generation, 一/不 tone sandhi, and neutral tones."""

from __future__ import annotations

import pytest

from scripts.pinyin_gen import generate_pinyin


# --- 1. Bug fix regression & Taiwan readings ---
@pytest.mark.parametrize(
    "zh,expected_substr",
    [
        ("我沒洗頭髮。", "tóu fà"),            # Regression: 髮 must be fà, NOT fǎ
        ("請問垃圾車幾點來？", "lè sè chē"),   # Taiwan pronunciation of 垃圾
        ("我得去醫院。", "děi qù"),
        ("一點也不便宜，貴得不得了。", "pián yi"),
        ("一點也不便宜，貴得不得了。", "bù dé liǎo"),
        ("幫我找間空房間。", "kōng fáng jiān"),
        ("我從昨天開始{body_part}痛。", "{body_part}"),
        ("天氣真好 ！", "hǎo!"),
        ("請問銀行在哪裡？", "yín háng"),
    ],
)
def test_pinyin_taiwan_and_polyphones(zh: str, expected_substr: str) -> None:
    py = generate_pinyin(zh)
    assert expected_substr in py, f"Expected '{expected_substr}' in '{py}'"


# --- 2. 不 tone sandhi before tone 1, 2, 3, 4 and standalone ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        ("不高", "Bù gāo"),           # before tone 1 -> bù
        ("不行", "Bù xíng"),          # before tone 2 -> bù
        ("不好", "Bù hǎo"),           # before tone 3 -> bù
        ("不要", "Bú yào"),           # before tone 4 -> bú
        ("不是", "Bú shì"),           # before tone 4 -> bú
        ("不錯", "Bú cuò"),           # before tone 4 -> bú
        ("不用", "Bú yòng"),          # before tone 4 -> bú
        ("不會", "Bú huì"),           # before tone 4 -> bú
        ("不", "Bù"),                 # standalone -> bù
        ("我不去。", "Wǒ bú qù."),    # mid-sentence before tone 4 -> bú
    ],
)
def test_bu_tone_sandhi(zh: str, expected: str) -> None:
    assert generate_pinyin(zh) == expected


# --- 3. 一 tone sandhi before tone 1, 2, 3, 4 AND preserved yī cases ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        # Sandhi applied
        ("一杯水", "Yì bēi shuǐ"),         # before tone 1 -> yì
        ("一班車", "Yì bān chē"),          # before tone 1 -> yì
        ("一年", "Yì nián"),               # before tone 2 -> yì
        ("一直", "Yì zhí"),                # before tone 2 -> yì
        ("一點", "Yì diǎn"),               # before tone 3 -> yì
        ("一起", "Yì qǐ"),                 # before tone 3 -> yì
        ("一個", "Yí gè"),                 # before tone 4 -> yí
        ("一下", "Yí xià"),                # before tone 4 -> yí
        ("一樣", "Yí yàng"),               # before tone 4 -> yí
        ("一輛車", "Yí liàng chē"),        # before tone 4 -> yí
        ("一定", "Yí dìng"),               # before tone 4 -> yí
        # Preserved yī (ordinals, dates, weekdays, counting, standalone)
        ("第一", "Dì yī"),
        ("一月", "Yī yuè"),
        ("星期一", "Xīng qí yī"),
        ("禮拜一", "Lǐ bài yī"),
        ("週一", "Zhōu yī"),
        ("一號", "Yī hào"),
        ("初一", "Chū yī"),
        ("一", "Yī"),
        ("一、二、三", "Yī, èr, sān"),
        ("統一發票", "Tǒng yī fā piào"),
    ],
)
def test_yi_tone_sandhi_and_exceptions(zh: str, expected: str) -> None:
    assert generate_pinyin(zh) == expected


# --- 4. Third-tone sandhi MUST NOT be recorded in standard Hanyu Pinyin ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        ("你好", "Nǐ hǎo"),
        ("可以", "Kě yǐ"),
        ("很冷", "Hěn lěng"),
        ("我買", "Wǒ mǎi"),
    ],
)
def test_third_tone_sandhi_not_written_in_pinyin(zh: str, expected: str) -> None:
    assert generate_pinyin(zh) == expected


# --- 5. Documented neutral-tone words ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        ("謝謝", "Xiè xie"),
        ("便宜", "Pián yi"),
        ("東西", "Dōng xi"),
        ("朋友", "Péng you"),
        ("不好意思", "Bù hǎo yì si"),
        ("麻煩", "Má fan"),
        ("舒服", "Shū fu"),
        ("衣服", "Yī fu"),
    ],
)
def test_neutral_tone_conventions(zh: str, expected: str) -> None:
    assert generate_pinyin(zh) == expected
