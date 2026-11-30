"""Unit tests for Mandarin number reading (phone yāo, prices, quantities, dates & times)."""

from __future__ import annotations

import pytest

from scripts.number_reading import number_to_chinese_text, read_phone_digits


@pytest.mark.parametrize(
    "phone,expected_tone3",
    [
        ("119", ["yao1", "yao1", "jiu3"]),
        ("1955", ["yao1", "jiu3", "wu3", "wu3"]),
        ("110", ["yao1", "yao1", "ling2"]),
        ("112", ["yao1", "yao1", "er4"]),
        ("0912-345-678", ["ling2", "jiu3", "yao1", "er4", "san1", "si4", "wu3", "liu4", "qi1", "ba1"]),
    ],
)
def test_phone_numbers_read_one_as_yao(phone: str, expected_tone3: list[str]) -> None:
    zh, tone3 = number_to_chinese_text(phone, before_text="請幫我打", after_text="")
    assert zh is None
    assert tone3 == expected_tone3
    assert read_phone_digits(phone) == expected_tone3


@pytest.mark.parametrize(
    "token,before,after,expected_zh",
    [
        # Prices
        ("500", "我要儲值", "元", "五百"),
        ("200", "這個", "元", "兩百"),
        ("2000", "押金", "元", "兩千"),
        ("150", "一共", "塊", "一百五十"),
        ("105", "一共", "元", "一百零五"),
        ("15000", "房租", "元", "一萬五千"),
        # Quantities
        ("2", "我要", "個", "兩"),
        ("1", "我要", "杯", "一"),
        ("12", "等", "分鐘", "十二"),
        ("25", "一共", "人", "二十五"),
        # Dates & times
        ("2026", "", "年", "二零二六"),
        ("1", "", "月", "一"),
        ("1", "", "號", "一"),
        ("2", "下午", "點", "兩"),
        ("8:30", "早上", "", "八點三十分"),
        ("2:05", "下午", "", "兩點零五分"),
        ("9:00", "明天", "", "九點"),
        ("2026/11/30", "", "", "二零二六年十一月三十號"),
    ],
)
def test_price_quantity_datetime_conversion(
    token: str, before: str, after: str, expected_zh: str
) -> None:
    zh, tone3 = number_to_chinese_text(token, before_text=before, after_text=after)
    assert tone3 is None
    assert zh == expected_zh
