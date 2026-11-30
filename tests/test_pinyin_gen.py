"""Unit tests for standard Hanyu Pinyin, 一/不 sandhi, spoken 3rd-tone sandhi, and number reading."""

from __future__ import annotations

import pytest

from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin


# --- 1. Regression & Taiwan readings ---
@pytest.mark.parametrize(
    "zh,expected_substr",
    [
        ("我沒洗頭髮。", "tóu fà"),
        ("請問垃圾車幾點來？", "lè sè chē"),
        ("我得去醫院。", "děi qù"),
        ("一點也不便宜，貴得不得了。", "pián yi"),
        ("一點也不便宜，貴得不得了。", "bù dé liǎo"),
        ("幫我找間空房間。", "kōng fáng jiān"),
        ("我從昨天開始{body_part}痛。", "{body_part}"),
        ("天氣真好 ！", "hǎo!"),
        ("請問銀行在哪裡？", "yín háng"),
        ("我今天不舒服。", "shū fu"),
        ("著火了！請幫我打119！", "Zháo huǒ le!"),
    ],
)
def test_pinyin_taiwan_and_polyphones(zh: str, expected_substr: str) -> None:
    py = generate_pinyin(zh)
    assert expected_substr in py, f"Expected '{expected_substr}' in '{py}'"


# --- 2. 不 tone sandhi before tone 1, 2, 3, 4 and standalone ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        ("不高", "Bù gāo"),
        ("不行", "Bù xíng"),
        ("不好", "Bù hǎo"),
        ("不要", "Bú yào"),
        ("不是", "Bú shì"),
        ("不錯", "Bú cuò"),
        ("不用", "Bú yòng"),
        ("不會", "Bú huì"),
        ("不", "Bù"),
        ("我不去。", "Wǒ bú qù."),
    ],
)
def test_bu_tone_sandhi(zh: str, expected: str) -> None:
    assert generate_pinyin(zh) == expected


# --- 3. 一 tone sandhi before tone 1, 2, 3, 4 AND preserved yī cases ---
@pytest.mark.parametrize(
    "zh,expected",
    [
        ("一杯水", "Yì bēi shuǐ"),
        ("一班車", "Yì bān chē"),
        ("一年", "Yì nián"),
        ("一直", "Yì zhí"),
        ("一點", "Yì diǎn"),
        ("一起", "Yì qǐ"),
        ("一個", "Yí gè"),
        ("一下", "Yí xià"),
        ("一樣", "Yí yàng"),
        ("一輛車", "Yí liàng chē"),
        ("一定", "Yí dìng"),
        # Preserved yī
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


# --- 4. Standard pinyin MUST NOT record 3rd-tone sandhi; pinyinSpoken MUST for 2-syllable chains ---
@pytest.mark.parametrize(
    "zh,expected_std,expected_spoken",
    [
        ("可以", "Kě yǐ", "Ké yǐ"),
        ("老闆", "Lǎo bǎn", "Láo bǎn"),
        ("五百", "Wǔ bǎi", "Wú bǎi"),
        ("我想", "Wǒ xiǎng", "Wó xiǎng"),
        ("哪裡", "Nǎ lǐ", "Ná lǐ"),
        ("管理費", "Guǎn lǐ fèi", "Guán lǐ fèi"),
        ("想請", "Xiǎng qǐng", "Xiáng qǐng"),
        ("健保卡", "Jiàn bǎo kǎ", "Jiàn báo kǎ"),
        ("你好", "Nǐ hǎo", "Ní hǎo"),
        ("很冷", "Hěn lěng", "Hén lěng"),
    ],
)
def test_third_tone_sandhi_standard_vs_spoken(
    zh: str, expected_std: str, expected_spoken: str
) -> None:
    assert generate_pinyin(zh) == expected_std
    spoken, long_chains = generate_spoken_pinyin(zh)
    assert spoken == expected_spoken
    assert long_chains == []


# --- 5. >=3 consecutive 3rd tones MUST NOT be auto-decided; MUST be flagged ---
@pytest.mark.parametrize(
    "zh,expected_chain,unchanged_prefix",
    [
        ("我想把頭髮剪短一點。", "我想把", "Wǒ xiǎng bǎ"),
        ("而且有點頭暈。", "且有點", "Ér qiě yǒu diǎn"),
        ("請你找醫生。", "請你找", "Qǐng nǐ zhǎo"),
        ("我要儲值悠遊卡五百元。", "卡五百", "kǎ wǔ bǎi"),
    ],
)
def test_three_or_more_third_tones_flagged_not_guessed(
    zh: str, expected_chain: str, unchanged_prefix: str
) -> None:
    spoken, long_chains = generate_spoken_pinyin(zh)
    assert expected_chain in long_chains
    if spoken is not None:
        assert unchanged_prefix in spoken  # the >=3 chain itself must stay untouched


# --- 6. Number reading integrated into pinyin ---
@pytest.mark.parametrize(
    "zh,expected_substr",
    [
        ("請幫我打119叫救護車！", "yāo yāo jiǔ"),
        ("我要打1955專線。", "yāo jiǔ wǔ wǔ"),
        ("請幫我打110報警！", "yāo yāo líng"),
        ("沒訊號可以打112。", "yāo yāo èr"),
        ("我要儲值500元。", "wǔ bǎi yuán"),
        ("這個200元。", "liǎng bǎi yuán"),
        ("我要買2個。", "liǎng gè"),
        ("我要1杯奶茶。", "yì bēi"),
        ("早上8:30集合。", "bā diǎn sān shí fēn"),
        ("2026年1月1號。", "Èr líng èr liù nián yī yuè yī hào"),
    ],
)
def test_number_reading_in_pinyin(zh: str, expected_substr: str) -> None:
    py = generate_pinyin(zh)
    assert expected_substr in py, f"Expected '{expected_substr}' in '{py}'"


# --- 7. Documented neutral-tone words ---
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
