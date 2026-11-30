"""Convert Arabic numbers inside Taiwan Traditional Chinese text into spoken Mandarin tone3 pinyin.

Supports 4 real-life contexts (even when display `zh` keeps Arabic digits):
1. Phone / hotline numbers (`1` read as `yāo` / `yao1`): 119, 1955, 110, 112, 09xx-xxx-xxx, 02-xxxx-xxxx.
2. Prices (`500元`, `200塊`, `1500元`, `NT$300`): uses `liǎng` (兩) for 200 / 2000 before currency units.
3. Quantities / general cardinal numbers (`2個` -> `liǎng gè`, `10分鐘`, `25`, `105`).
4. Dates & times (`8:30`, `14:05`, `9:00`, `2026年`, `11月30日`, `1月1號`, `2點` -> `liǎng diǎn`).
"""

from __future__ import annotations

import re
from typing import Literal

NumberOneReading = Literal["yao", "yi"]

DIGIT_TONE3: dict[str, str] = {
    "0": "ling2",
    "1": "yi1",
    "2": "er4",
    "3": "san1",
    "4": "si4",
    "5": "wu3",
    "6": "liu4",
    "7": "qi1",
    "8": "ba1",
    "9": "jiu3",
}

KNOWN_HOTLINES: frozenset[str] = frozenset({
    "110", "112", "113", "119", "165", "1922", "1925", "1955", "1957", "1980", "1990", "1995", "1999",
})

# Measure words & currency units where 2 / 200 / 2000 uses 兩 (liang3) in Taiwan Mandarin
LIANG_UNITS: frozenset[str] = frozenset(
    "元塊個張杯碗份瓶件雙套本支枝條位名人天年次點小時分鐘秒公里公尺公斤克斤樓房間台輛班趟"
)

_PHONE_CONTEXT_BEFORE = re.compile(r"(打|撥|撥打|專線|電話|號碼|熱線|聯絡|呼叫)\s*$")
_PHONE_CONTEXT_AFTER = re.compile(r"^\s*(專線|報案|報警|急救|叫救護車|熱線|號碼)")
_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
_DATE_SLASH_RE = re.compile(r"^(?:(\d{4})[/-])?(\d{1,2})[/-](\d{1,2})$")


DIGIT_HAN: dict[str, str] = {
    "0": "零",
    "1": "幺",
    "2": "二",
    "3": "三",
    "4": "四",
    "5": "五",
    "6": "六",
    "7": "七",
    "8": "八",
    "9": "九",
}


def read_phone_digits(
    num_str: str,
    number_one_reading: NumberOneReading = "yao",
) -> list[str]:
    """Read phone/hotline digits one by one, with '1' configured as 'yao' (default) or 'yi'."""
    if number_one_reading not in ("yao", "yi"):
        raise ValueError(f"Invalid number_one_reading: {number_one_reading!r} (expected 'yao' or 'yi')")
    one_tone = "yao1" if number_one_reading == "yao" else "yi1"
    out: list[str] = []
    for ch in num_str:
        if ch == "1":
            out.append(one_tone)
        elif ch in DIGIT_TONE3:
            out.append(DIGIT_TONE3[ch])
    return out


def read_phone_digits_detailed(
    num_str: str,
    number_one_reading: NumberOneReading = "yao",
) -> list[tuple[str, str]]:
    """Return list of (han_digit_surface, tone3) pairs for phone/hotline numbers."""
    if number_one_reading not in ("yao", "yi"):
        raise ValueError(f"Invalid number_one_reading: {number_one_reading!r} (expected 'yao' or 'yi')")
    one_pair = ("幺", "yao1") if number_one_reading == "yao" else ("一", "yi1")
    out: list[tuple[str, str]] = []
    for ch in num_str:
        if ch == "1":
            out.append(one_pair)
        elif ch in DIGIT_TONE3:
            out.append((DIGIT_HAN[ch], DIGIT_TONE3[ch]))
    return out


def read_year_digits(year_str: str) -> list[str]:
    """Read 4-digit year digit-by-digit (2026 -> er4 ling2 er4 liu4)."""
    return [DIGIT_TONE3[ch] for ch in year_str if ch in DIGIT_TONE3]


def _int_to_chinese_chars(n: int, use_liang_for_two: bool = False) -> str:
    """Convert non-negative integer (0..99,999,999) into Chinese numeral characters.

    Returns Chinese characters so downstream pinyin_gen applies 一/不 sandhi consistently!
    """
    if n == 0:
        return "零"
    digits = "零一二三四五六七八九"

    if n == 2 and use_liang_for_two:
        return "兩"

    def _under_10000(x: int, is_top: bool) -> str:
        if x == 0:
            return ""
        parts: list[str] = []
        thou = x // 1000
        hund = (x % 1000) // 100
        tens = (x % 100) // 10
        ones = x % 10

        need_zero = False
        if thou > 0:
            d = "兩" if (thou == 2 and is_top and use_liang_for_two) else digits[thou]
            parts.append(d + "千")
        if hund > 0:
            d = "兩" if (hund == 2 and thou == 0 and is_top and use_liang_for_two) else digits[hund]
            parts.append(d + "百")
        elif thou > 0 and (tens > 0 or ones > 0):
            need_zero = True

        if tens > 0:
            if need_zero:
                parts.append("零")
                need_zero = False
            if tens == 1 and thou == 0 and hund == 0 and is_top:
                parts.append("十")
            else:
                parts.append(digits[tens] + "十")
        elif hund > 0 and ones > 0:
            need_zero = True

        if ones > 0:
            if need_zero:
                parts.append("零")
            parts.append(digits[ones])
        return "".join(parts)

    wan = n // 10000
    rem = n % 10000
    if wan == 0:
        return _under_10000(rem, is_top=True)
    wan_str = "兩" if (wan == 2 and use_liang_for_two) else _under_10000(wan, is_top=True)
    if rem == 0:
        return wan_str + "萬"
    rem_str = _under_10000(rem, is_top=False)
    if rem < 1000:
        return wan_str + "萬零" + rem_str
    return wan_str + "萬" + rem_str


def number_to_chinese_text(
    token: str,
    before_text: str = "",
    after_text: str = "",
    mode: str = "auto",
    number_one_reading: NumberOneReading = "yao",
) -> tuple[str | None, list[str] | None]:
    """Convert an Arabic numeric token into either Chinese chars (for normal sandhi) or direct tone3 list.

    Returns (chinese_chars, direct_tone3_list): exactly one is non-None.
    - Phone/hotline numbers return direct_tone3_list (so '1' stays 'yao1' unambiguously).
    - Prices, quantities, dates, times return chinese_chars so 一/不 sandhi & 兩 rules apply seamlessly.
    """
    tok = token.strip()
    if not tok:
        return None, None

    # 1. Time format HH:MM (e.g. 8:30, 14:05, 9:00, 2:30)
    m_time = _TIME_RE.fullmatch(tok)
    if mode == "time" or m_time:
        if m_time:
            hh = int(m_time.group(1))
            mm = int(m_time.group(2))
            h_zh = _int_to_chinese_chars(hh, use_liang_for_two=True) + "點"
            if mm == 0:
                return h_zh, None
            if mm < 10:
                return f"{h_zh}零{_int_to_chinese_chars(mm)}分", None
            return f"{h_zh}{_int_to_chinese_chars(mm)}分", None

    # 2. Date format YYYY/MM/DD or MM/DD
    m_date = _DATE_SLASH_RE.fullmatch(tok)
    if mode == "date" or m_date:
        if m_date:
            yr, mo, dy = m_date.group(1), int(m_date.group(2)), int(m_date.group(3))
            parts: list[str] = []
            if yr:
                yr_map = str.maketrans("0123456789", "零一二三四五六七八九")
                parts.append(yr.translate(yr_map) + "年")
            parts.append(_int_to_chinese_chars(mo) + "月")
            parts.append(_int_to_chinese_chars(dy) + "號")
            return "".join(parts), None

    # Clean phone hyphens/spaces for detection
    digits_only = re.sub(r"[-\s]", "", tok)
    if not digits_only.isdigit():
        return None, None

    # 3. Phone / hotline detection
    is_phone = (
        mode == "phone"
        or digits_only in KNOWN_HOTLINES
        or (len(digits_only) >= 8 and digits_only.startswith("0"))
        or ("-" in tok and len(digits_only) >= 7)
        or (
            bool(_PHONE_CONTEXT_BEFORE.search(before_text) or _PHONE_CONTEXT_AFTER.search(after_text))
            and not (after_text[:1] in LIANG_UNITS or after_text[:1] in ("年", "月", "日", "號"))
        )
    )
    if is_phone:
        return None, read_phone_digits(digits_only, number_one_reading=number_one_reading)

    # 4. Year followed by 年 (e.g. 2026年 -> 二零二六年)
    if len(digits_only) == 4 and after_text.startswith("年"):
        yr_map = str.maketrans("0123456789", "零一二三四五六七八九")
        return digits_only.translate(yr_map), None

    # 5. Price / Quantity / Date-day / General cardinal number
    val = int(digits_only)
    next_char = after_text[:1]
    is_date_ordinal = next_char in ("月", "日", "號") or before_text.endswith(("第", "星期", "禮拜", "週", "初"))
    use_liang = (mode in ("price", "quantity") or next_char in LIANG_UNITS) and not is_date_ordinal
    return _int_to_chinese_chars(val, use_liang_for_two=use_liang), None
