"""Unit tests for Taiwan-aware pinyin generation."""

from __future__ import annotations

import pytest

from scripts.pinyin_gen import generate_pinyin


@pytest.mark.parametrize(
    "zh,expected_substr",
    [
        ("請問垃圾車幾點來？", "lè sè chē"),
        ("我得去醫院。", "děi qù"),
        ("一點也不便宜，貴得不得了。", "pián yí"),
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
