"""Regression tests covering every single character in POLYPHONE_WATCHLIST (34 chars)."""

from __future__ import annotations

import pytest

from scripts.pinyin_gen import POLYPHONE_WATCHLIST, detect_polyphone_watchlist, generate_pinyin
from scripts.viread_gen import generate_viread

# One realistic everyday Taiwan context phrase per watchlist character (all 34 covered!)
POLYPHONE_REGRESSION_CASES: list[tuple[str, str, str]] = [
    ("著", "著火了，請打119！", "Zháo huǒ le"),
    ("行", "請問銀行在哪裡？", "yín háng"),
    ("還", "我還沒收到薪水。", "hái méi"),
    ("重", "這裡發生嚴重車禍。", "yán zhòng"),
    ("長", "請問要等多長時間？", "duō cháng"),
    ("得", "我得去醫院。", "děi qù"),
    ("地", "請問地址怎麼寫？", "dì zhǐ"),
    ("發", "我發燒了。", "fā shāo"),
    ("調", "可以幫我調整一下嗎？", "tiáo zhěng"),
    ("假", "我想請病假。", "bìng jià"),
    ("了", "我的護照不見了。", "bú jiàn le"),
    ("好", "不好意思，請問一下。", "Bù hǎo"),
    ("數", "請問人數有幾位？", "rén shù"),
    ("為", "請問為什麼要扣款？", "wèi shén me"),
    ("藏", "這個要冷藏嗎？", "lěng cáng"),
    ("傳", "我傳LINE給你。", "chuán"),
    ("載", "發票存載具就好。", "zài jù"),
    ("乾", "衣服還沒乾。", "gān"),
    ("都", "我什麼都沒吃。", "dōu méi"),
    ("便", "附近有便利商店嗎？", "biàn lì"),
    ("覺", "我覺得頭很暈。", "jué de"),
    ("差", "我的中文很差。", "hěn chà"),
    ("看", "我想去看醫生。", "kàn yī shēng"),
    ("倒", "有人暈倒了！", "yūn dǎo"),
    ("量", "請幫我量體溫。", "liáng tǐ wēn"),
    ("降", "體溫降下來了嗎？", "jiàng xià"),
    ("率", "請問今天匯率是多少？", "huì lǜ"),
    ("曲", "請問有歌曲嗎？", "gē qǔ"),
    ("單", "請給我帳單。", "zhàng dān"),
    ("朝", "出口朝左邊走。", "cháo zuǒ"),
    ("咽", "我的咽喉很痛。", "yān hóu"),
    ("校", "請問學校在哪裡？", "xué xiào"),
    ("種", "我要這一種。", "yì zhǒng"),
    ("轉", "下一站要轉車嗎？", "zhuǎn chē"),
]


def test_every_watchlist_char_has_regression_case() -> None:
    tested_chars = {ch for ch, _, _ in POLYPHONE_REGRESSION_CASES}
    missing = set(POLYPHONE_WATCHLIST) - tested_chars
    assert missing == set(), f"Missing watchlist regression tests for: {missing}"


@pytest.mark.parametrize("char,zh,expected_py_substr", POLYPHONE_REGRESSION_CASES)
def test_polyphone_watchlist_detection_and_pinyin(
    char: str, zh: str, expected_py_substr: str
) -> None:
    detected = detect_polyphone_watchlist(zh)
    assert char in detected, f"Watchlist char '{char}' not detected in '{zh}'"

    py = generate_pinyin(zh)
    assert expected_py_substr in py, f"For '{char}' in '{zh}': expected '{expected_py_substr}' in '{py}'"

    _, warns = generate_viread(zh)
    assert any("đa âm - cần người xác nhận" in w and char in w for w in warns), (
        f"Expected polyphone warning for '{char}' in {warns}"
    )
