"""Standard Hanyu Pinyin + Spoken Pinyin generator with number reading and 一/不/3rd-tone sandhi.

Conventions (documented in docs/pronunciation_rules.md):
1. Standard `pinyin`:
   - Records tone sandhi for 不 (bù -> bú before tone 4) and 一 (yī -> yí before tone 4;
     yī -> yì before tone 1/2/3), preserving yī in ordinals (第一), dates/weekdays
     (一月, 星期一, 禮拜一, 週一, 一號, 初一), numbers/counting, and standalone.
   - Does NOT record 3rd-tone sandhi in standard `pinyin` (你好 stays Nǐ hǎo).
   - Expands Arabic numbers (phone `1` -> `yāo`, prices, quantities, dates & times) into full pinyin.
2. Spoken `pinyinSpoken` (and input to `viRead`):
   - Applies 3rd-tone sandhi ONLY to exact 2-syllable consecutive tone-3 runs within a clause
     (e.g., 可以 -> Ké yǐ, 老闆 -> Láo bǎn, 五百 -> Wú bǎi, 健保卡 -> Jiàn báo kǎ).
   - For runs of >=3 consecutive tone-3 syllables (e.g., 我想把, 而且有點), does NOT auto-decide;
     returns them as reviewer flags.
3. Neutral-tone & Taiwan-specific pronunciation review terms:
   - Never silently over-decides Taiwan spoken variants in bulk; flags candidate words
     (便宜, 這個, 垃圾, 頭髮, 舒服, 知道, 星期, etc.) for Taiwanese reviewer confirmation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pypinyin import Style, load_phrases_dict, load_single_dict, pinyin

from scripts.number_reading import NumberOneReading, number_to_chinese_text, read_phone_digits_detailed

# --- Polyphone & documented neutral-tone dictionary ---
TAIWAN_PHRASES_PINYIN: dict[str, list[list[str]]] = {
    # Taiwan-authentic readings (also tracked in TAIWAN_REVIEW_TERMS for human verification)
    "垃圾": [["lè"], ["sè"]],
    "垃圾車": [["lè"], ["sè"], ["chē"]],
    "垃圾分類": [["lè"], ["sè"], ["fēn"], ["lèi"]],
    "垃圾桶": [["lè"], ["sè"], ["tǒng"]],
    "垃圾袋": [["lè"], ["sè"], ["dài"]],
    "頭髮": [["tóu"], ["fà"]],
    "銀行": [["yín"], ["háng"]],
    "星期": [["xīng"], ["qí"]],
    "研究": [["yán"], ["jiù"]],
    "企業": [["qì"], ["yè"]],
    "星期一": [["xīng"], ["qí"], ["yī"]],
    "禮拜一": [["lǐ"], ["bài"], ["yī"]],
    "週一": [["zhōu"], ["yī"]],
    "一月": [["yī"], ["yuè"]],
    "第一": [["dì"], ["yī"]],
    # Polyphone disambiguation
    "便宜": [["pián"], ["yi"]],
    "不便宜": [["bù"], ["pián"], ["yi"]],
    "不得了": [["bù"], ["dé"], ["liǎo"]],
    "方便": [["fāng"], ["biàn"]],
    "得去": [["děi"], ["qù"]],
    "得看": [["děi"], ["kàn"]],
    "得等": [["děi"], ["děng"]],
    "空房間": [["kōng"], ["fáng"], ["jiān"]],
    "玩得": [["wán"], ["de"]],
    "貴得": [["guì"], ["de"]],
    "聽得懂": [["tīng"], ["de"], ["dǒng"]],
    "看得懂": [["kàn"], ["de"], ["dǒng"]],
    "覺得": [["jué"], ["de"]],
    "記得": [["jì"], ["de"]],
    "得了": [["dé"], ["le"]],
    "了解": [["liǎo"], ["jiě"]],
    "發票": [["fā"], ["piào"]],
    "統一發票": [["tǒng"], ["yī"], ["fā"], ["piào"]],
    "出發": [["chū"], ["fā"]],
    "發現": [["fā"], ["xiàn"]],
    "發燒": [["fā"], ["shāo"]],
    "著火": [["zháo"], ["huǒ"]],
    "著火了": [["zháo"], ["huǒ"], ["le"]],
    "著急": [["zháo"], ["jí"]],
    "睡著": [["shuì"], ["zháo"]],
    "睡不著": [["shuì"], ["bù"], ["zháo"]],
    "睡不著覺": [["shuì"], ["bù"], ["zháo"], ["jiào"]],
    "多長": [["duō"], ["cháng"]],
    "很長": [["hěn"], ["cháng"]],
    "太長": [["tài"], ["cháng"]],
    "長度": [["cháng"], ["dù"]],
    "調整": [["tiáo"], ["zhěng"]],
    "調高": [["tiáo"], ["gāo"]],
    "調低": [["tiáo"], ["dī"]],
    "調查": [["diào"], ["chá"]],
    "乾淨": [["gān"], ["jìng"]],
    "沒乾": [["méi"], ["gān"]],
    "還沒乾": [["hái"], ["méi"], ["gān"]],
    "烘乾": [["hōng"], ["gān"]],
    "餅乾": [["bǐng"], ["gān"]],
    "暈倒": [["yūn"], ["dǎo"]],
    "昏倒": [["hūn"], ["dǎo"]],
    "摔倒": [["shuāi"], ["dǎo"]],
    "跌倒": [["diē"], ["dǎo"]],
    "倒下": [["dǎo"], ["xià"]],
    "量體溫": [["liáng"], ["tǐ"], ["wēn"]],
    "量血壓": [["liáng"], ["xuè"], ["yā"]],
    "量身高": [["liáng"], ["shēn"], ["gāo"]],
    "還好": [["hái"], ["hǎo"]],
    "還有": [["hái"], ["yǒu"]],
    "還沒": [["hái"], ["méi"]],
    "還是": [["hái"], ["shì"]],
    "還給": [["huán"], ["gěi"]],
    "歸還": [["guī"], ["huán"]],
    "還錢": [["huán"], ["qián"]],
    "不行": [["bù"], ["xíng"]],
    "行李": [["xíng"], ["lǐ"]],
    "醫院": [["yī"], ["yuàn"]],
    "醫生": [["yī"], ["shēng"]],
    "請問": [["qǐng"], ["wèn"]],
    "對不起": [["duì"], ["bu"], ["qǐ"]],
    "知道": [["zhī"], ["dào"]],
    "沒關係": [["méi"], ["guān"], ["xi"]],
    # Documented neutral-tone disyllabic words (flagged for Taiwanese review where variants exist)
    "謝謝": [["xiè"], ["xie"]],
    "東西": [["dōng"], ["xi"]],
    "朋友": [["péng"], ["you"]],
    "意思": [["yì"], ["si"]],
    "不好意思": [["bù"], ["hǎo"], ["yì"], ["si"]],
    "麻煩": [["má"], ["fan"]],
    "什麼": [["shén"], ["me"]],
    "甚麼": [["shén"], ["me"]],
    "怎麼": [["zěn"], ["me"]],
    "客氣": [["kè"], ["qi"]],
    "不客氣": [["bú"], ["kè"], ["qi"]],
    "喜歡": [["xǐ"], ["huan"]],
    "地方": [["dì"], ["fang"]],
    "衣服": [["yī"], ["fu"]],
    "時候": [["shí"], ["hou"]],
    "認識": [["rèn"], ["shi"]],
    "告訴": [["gào"], ["su"]],
    "清楚": [["qīng"], ["chu"]],
    "舒服": [["shū"], ["fu"]],
    "不舒服": [["bù"], ["shū"], ["fu"]],
    "休息": [["xiū"], ["xi"]],
    "先生": [["xiān"], ["sheng"]],
    "小姐": [["xiǎo"], ["jie"]],
    "漂亮": [["piào"], ["liang"]],
    "熱鬧": [["rè"], ["nao"]],
    "關係": [["guān"], ["xi"]],
    "鼻子": [["bí"], ["zi"]],
    "房子": [["fáng"], ["zi"]],
    "肚子": [["dù"], ["zi"]],
    "孩子": [["hái"], ["zi"]],
    "筷子": [["kuài"], ["zi"]],
    "杯子": [["bēi"], ["zi"]],
    "鞋子": [["xié"], ["zi"]],
    "耳朵": [["ěr"], ["duo"]],
    "一個": [["yí"], ["gè"]],
}

load_single_dict({ord("乾"): "gān"})
load_phrases_dict(TAIWAN_PHRASES_PINYIN)

# 34 high-risk polyphone characters (破音字) — any phrase containing them is flagged in viReadWarn
# as "đa âm - cần người xác nhận" and prioritized at the top of review CSVs.
POLYPHONE_WATCHLIST: tuple[str, ...] = (
    "著", "行", "還", "重", "長", "得", "地", "發", "調", "假",
    "了", "好", "數", "為", "藏", "傳", "載", "乾", "都", "便",
    "覺", "差", "看", "倒", "量", "降", "率", "曲", "單", "朝",
    "咽", "校", "種", "轉",
)
_POLYPHONE_WATCHLIST_SET: frozenset[str] = frozenset(POLYPHONE_WATCHLIST)


def detect_polyphone_watchlist(zh_text: str) -> list[str]:
    """Return unique watchlist polyphone characters appearing in zh_text (order preserved)."""
    found: list[str] = []
    for ch in zh_text:
        if ch in _POLYPHONE_WATCHLIST_SET and ch not in found:
            found.append(ch)
    return found


# Terms with Taiwan-specific spoken / neutral-tone variation — explicitly flagged for Taiwanese confirmation
TAIWAN_PRONUNCIATION_REVIEW_TERMS: dict[str, str] = {
    "便宜": "pián yi / pián yí (thanh nhẹ hay thanh 2 kiểu Đài)",
    "這個": "zhè gè / khẩu ngữ Đài hay đọc zhèi ge",
    "那個": "nà gè / khẩu ngữ Đài hay đọc nèi ge",
    "垃圾": "lè sè (âm Đài, khác Đại lục lājī)",
    "頭髮": "tóu fà (khẩu ngữ) / từ điển MOE ghi tóu fǎ",
    "星期": "xīng qí (âm Đài) / xīng qī",
    "舒服": "shū fu / shū fú",
    "謝謝": "xiè xie (thanh nhẹ) / xiè xiè",
    "麻煩": "má fan / má fán",
    "不好意思": "yì si (thanh nhẹ) / yì sī",
    "知道": "zhī dào (Đài thường đọc rõ thanh 4) / zhī dao",
    "咳嗽": "ké sòu (Đài thường đọc thanh 4) / ké sou",
    "東西": "dōng xi (thanh nhẹ)",
    "朋友": "péng you / péng yǒu",
    "衣服": "yī fu / yī fú",
    "時候": "shí hou / shí hòu",
    "關係": "guān xi / guān xì",
    "告訴": "gào su / gào sù",
    "漂亮": "piào liang / piào liàng",
    "認識": "rèn shi / rèn shì",
    "清楚": "qīng chu / qīng chǔ",
    "休息": "xiū xi / xiū xí",
    "耳朵": "ěr duo / ěr duǒ",
}

_SLOT_RE = re.compile(r"(\{[a-z0-9_]+\})")
_CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
_NUMBER_TOKEN_RE = re.compile(
    r"(?:\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}[/-]\d{1,2}|\d{1,2}:\d{2}|0\d{1,3}-\d{3,4}-\d{3,4}|\d+)"
)

_PUNCT_MAP = {
    "，": ",",
    "。": ".",
    "？": "?",
    "！": "!",
    "、": ",",
    "：": ":",
    "；": ";",
    "（": "(",
    "）": ")",
    "「": '"',
    "」": '"',
    "……": "...",
    "…": "...",
}

_CLAUSE_BREAK_CHARS = frozenset("，。？！、；：,.?!;:")

_TONE_MARKS: dict[str, tuple[str, str, str, str]] = {
    "a": ("ā", "á", "ǎ", "à"),
    "e": ("ē", "é", "ě", "è"),
    "i": ("ī", "í", "ǐ", "ì"),
    "o": ("ō", "ó", "ǒ", "ò"),
    "u": ("ū", "ú", "ǔ", "ù"),
    "ü": ("ǖ", "ǘ", "ǚ", "ǜ"),
}

_YI_KEEP_PREV_CHARS = frozenset("第初週周統專唯之萬零〇○一二三四五六七八九十百千")
_YI_KEEP_NEXT_CHARS = frozenset("月號樓層路零〇○一二三四五六七八九十、到至或")
_YI_KEEP_PREV_TWO = frozenset({"星期", "禮拜", "統一", "萬分"})


@dataclass
class TokenUnit:
    kind: str       # "syllable" | "phone_syllable" | "slot" | "punct" | "raw"
    surface: str    # original Chinese char, digit, slot, or punct
    tone3: str      # tone3 syllable (for kind in syllable/phone_syllable), else raw text


def detect_taiwan_pronunciation_review_terms(zh_text: str) -> list[str]:
    """Return list of Taiwan-specific / neutral-tone terms present in zh_text needing confirmation."""
    found: list[str] = []
    for term, note in TAIWAN_PRONUNCIATION_REVIEW_TERMS.items():
        if term in zh_text:
            found.append(f"{term} ({note})")
    return found


def tone3_to_tone_mark(syllable: str) -> str:
    """Convert numbered pinyin (e.g. 'lv4', 'ni3', 'xie5') to diacritic tone mark ('lǜ', 'nǐ', 'xie')."""
    s = syllable.replace("v", "ü").replace("u:", "ü")
    if not s or not s[-1].isdigit():
        return s
    tone = int(s[-1])
    base = s[:-1]
    if tone not in (1, 2, 3, 4):
        return base

    for vowel in ("a", "e"):
        if vowel in base:
            return base.replace(vowel, _TONE_MARKS[vowel][tone - 1], 1)
    if "ou" in base:
        return base.replace("o", _TONE_MARKS["o"][tone - 1], 1)
    for idx in range(len(base) - 1, -1, -1):
        ch = base[idx]
        if ch in _TONE_MARKS:
            return base[:idx] + _TONE_MARKS[ch][tone - 1] + base[idx + 1 :]
    return base


def _extract_tone(syl_tone3: str) -> int:
    if syl_tone3 and syl_tone3[-1].isdigit():
        return int(syl_tone3[-1])
    return 5


def _should_keep_yi1(chars: list[str], idx: int) -> bool:
    n = len(chars)
    if idx + 1 >= n or not _CJK_CHAR_RE.fullmatch(chars[idx + 1]):
        return True
    prev_ch = chars[idx - 1] if idx > 0 else ""
    next_ch = chars[idx + 1]
    if prev_ch in _YI_KEEP_PREV_CHARS:
        return True
    if idx >= 2 and (chars[idx - 2] + chars[idx - 1]) in _YI_KEEP_PREV_TWO:
        return True
    if next_ch in _YI_KEEP_NEXT_CHARS:
        return True
    return False


def _apply_yi_bu_sandhi(chars: list[str], tone3_list: list[str]) -> list[str]:
    """Apply standard Hanyu Pinyin tone sandhi for 不 and 一 (NO 3rd-tone sandhi)."""
    result = list(tone3_list)
    n = len(chars)
    for i, ch in enumerate(chars):
        if ch == "不":
            if _extract_tone(result[i]) == 5:
                continue
            if i + 1 < n and _CJK_CHAR_RE.fullmatch(chars[i + 1]):
                next_tone = _extract_tone(result[i + 1])
                result[i] = "bu2" if next_tone == 4 else "bu4"
            else:
                result[i] = "bu4"
        elif ch == "一":
            if _should_keep_yi1(chars, i):
                result[i] = "yi1"
            else:
                next_tone = _extract_tone(result[i + 1])
                if next_tone == 4:
                    result[i] = "yi2"
                elif next_tone in (1, 2, 3):
                    result[i] = "yi4"
                else:
                    result[i] = "yi2" if chars[i + 1] in ("個", "下", "樣") else "yi4"
    return result


def _expand_numbers_in_segment(
    segment: str,
    number_one_reading: NumberOneReading = "yao",
) -> list[tuple[str, str | list[str]]]:
    """Split a non-slot segment into normal text runs (with non-phone numbers expanded to Han chars)
    and phone-digit tone3 lists.
    """
    pieces: list[tuple[str, str | list[str]]] = []
    pos = 0
    buf_text: list[str] = []

    def _flush_buf() -> None:
        if buf_text:
            pieces.append(("text", "".join(buf_text)))
            buf_text.clear()

    for m in _NUMBER_TOKEN_RE.finditer(segment):
        start, end = m.span()
        before_raw = segment[:start]
        after_raw = segment[end:]
        if start > pos:
            buf_text.append(segment[pos:start])

        num_tok = m.group(0)
        zh_equiv, phone_tone3 = number_to_chinese_text(
            num_tok,
            before_text=before_raw,
            after_text=after_raw,
            number_one_reading=number_one_reading,
        )
        if phone_tone3 is not None:
            _flush_buf()
            pieces.append(
                ("phone", read_phone_digits_detailed(num_tok, number_one_reading=number_one_reading))
            )
        elif zh_equiv is not None:
            buf_text.append(zh_equiv)
        else:
            buf_text.append(num_tok)
        pos = end

    if pos < len(segment):
        buf_text.append(segment[pos:])
    _flush_buf()
    return pieces


def tokenize_to_standard_units(
    zh_text: str,
    number_one_reading: NumberOneReading = "yao",
) -> list[TokenUnit]:
    """Tokenize Chinese text (with numbers and {slots}) into standard Hanyu Pinyin TokenUnits."""
    units: list[TokenUnit] = []
    for part in _SLOT_RE.split(zh_text.strip()):
        if not part:
            continue
        if _SLOT_RE.fullmatch(part):
            units.append(TokenUnit(kind="slot", surface=part, tone3=part))
            continue

        cleaned_part = re.sub(r"\s+([，。？！、：；……])", r"\1", part)
        for pkind, payload in _expand_numbers_in_segment(cleaned_part, number_one_reading=number_one_reading):
            if pkind == "phone":
                assert isinstance(payload, list)
                for surf, syl in payload:
                    units.append(TokenUnit(kind="phone_syllable", surface=surf, tone3=syl))
                continue

            assert isinstance(payload, str)
            for m in re.finditer(r"[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+", payload):
                chunk = m.group(0)
                if _CJK_CHAR_RE.fullmatch(chunk[0]):
                    syls = [
                        item[0]
                        for item in pinyin(
                            chunk,
                            style=Style.TONE3,
                            neutral_tone_with_five=True,
                            heteronym=False,
                            errors="default",
                        )
                    ]
                    chars = list(chunk)
                    if len(syls) == len(chars):
                        syls = _apply_yi_bu_sandhi(chars, syls)
                        for c, s in zip(chars, syls):
                            units.append(TokenUnit(kind="syllable", surface=c, tone3=s))
                    else:
                        for s in syls:
                            units.append(TokenUnit(kind="syllable", surface=s, tone3=s))
                else:
                    # Punctuation / Latin words
                    mapped = chunk
                    for fw, asc in _PUNCT_MAP.items():
                        mapped = mapped.replace(fw, asc)
                    mapped = mapped.strip()
                    if not mapped:
                        continue
                    if all(ch in ",.?!:;()\"" or ch == "." for ch in mapped):
                        units.append(TokenUnit(kind="punct", surface=chunk, tone3=mapped))
                    else:
                        for tok in mapped.split():
                            if tok in (",", ".", "?", "!", ":", ";", ")", "..."):
                                units.append(TokenUnit(kind="punct", surface=tok, tone3=tok))
                            else:
                                units.append(TokenUnit(kind="raw", surface=tok, tone3=tok))
    return units


def apply_spoken_third_tone_sandhi(
    units: list[TokenUnit],
) -> tuple[list[TokenUnit], bool, list[str]]:
    """Apply real spoken 3rd-tone sandhi to TokenUnits (including phone/number digits!).

    Rules:
    - Exact 2 consecutive tone-3 syllables (within the same clause, across both regular
      syllables and digit/phone syllables): first syllable shifts tone 3 -> tone 2.
    - >=3 consecutive tone-3 syllables (including e.g. 1955 -> 九五五, 595 -> 五九五):
      DO NOT auto-decide; keep original tones and record the chain in `long_chains`
      for human reviewer confirmation.
    """
    out = [TokenUnit(u.kind, u.surface, u.tone3) for u in units]
    changed = False
    long_chains: list[str] = []
    spoken_kinds = ("syllable", "phone_syllable")

    i = 0
    n = len(out)
    while i < n:
        if out[i].kind in spoken_kinds and _extract_tone(out[i].tone3) == 3:
            j = i
            while j < n and out[j].kind in spoken_kinds and _extract_tone(out[j].tone3) == 3:
                j += 1
            run_len = j - i
            if run_len == 2:
                base = out[i].tone3[:-1]
                out[i].tone3 = f"{base}2"
                changed = True
            elif run_len >= 3:
                chain_surface = "".join(out[k].surface for k in range(i, j))
                long_chains.append(chain_surface)
            i = j
        else:
            i += 1
    return out, changed, long_chains


def _format_units_to_pinyin(units: list[TokenUnit]) -> str:
    tokens: list[str] = []
    for u in units:
        if u.kind in ("syllable", "phone_syllable"):
            tokens.append(tone3_to_tone_mark(u.tone3))
        elif u.kind == "slot":
            tokens.append(u.tone3)
        elif u.kind == "punct":
            if tokens:
                tokens[-1] = tokens[-1] + u.tone3
            else:
                tokens.append(u.tone3)
        else:
            tokens.append(u.tone3)

    joined = " ".join(tokens)
    joined = re.sub(r"\s+([,\.\?\!:;\)])", r"\1", joined)
    joined = re.sub(r"\(\s+", "(", joined)
    joined = re.sub(r"\s+", " ", joined).strip()
    if joined and not joined.startswith("{"):
        joined = joined[0].upper() + joined[1:]
    joined = re.sub(
        r"([\.\?\!]\s+)([^\s\{])",
        lambda m: m.group(1) + m.group(2).upper(),
        joined,
    )
    return joined


def generate_pinyin(
    zh_text: str,
    number_one_reading: NumberOneReading = "yao",
) -> str:
    """Generate standard Hanyu Pinyin (with 一/不 sandhi & number reading; NO 3rd-tone sandhi)."""
    units = tokenize_to_standard_units(zh_text, number_one_reading=number_one_reading)
    return _format_units_to_pinyin(units)


def generate_spoken_pinyin(
    zh_text: str,
    number_one_reading: NumberOneReading = "yao",
) -> tuple[str | None, list[str]]:
    """Generate optional spoken pinyin reflecting exact 2-syllable 3rd-tone sandhi
    and configured numberOneReading ('yao' vs 'yi').

    Returns (pinyinSpoken_or_None_if_unchanged, list_of_long_3rd_tone_chains_for_review).
    """
    units = tokenize_to_standard_units(zh_text, number_one_reading=number_one_reading)
    spoken_units, changed, long_chains = apply_spoken_third_tone_sandhi(units)
    has_phone_one = any(
        u.kind == "phone_syllable" and u.tone3 in ("yao1", "yi1")
        for u in spoken_units
    )
    if not changed and not (has_phone_one and number_one_reading == "yi"):
        return None, long_chains
    return _format_units_to_pinyin(spoken_units), long_chains


def generate_pinyin_tone3_list(
    zh_text: str,
    apply_spoken_sandhi: bool = False,
    number_one_reading: NumberOneReading = "yao",
) -> list[str]:
    """Return list of tone3 syllables / {slot} tokens."""
    units = tokenize_to_standard_units(zh_text, number_one_reading=number_one_reading)
    if apply_spoken_sandhi:
        units, _, _ = apply_spoken_third_tone_sandhi(units)
    out: list[str] = []
    for u in units:
        if u.kind in ("syllable", "phone_syllable", "slot"):
            out.append(u.tone3)
        elif u.kind == "raw":
            for sub in re.findall(r"[A-Za-z0-9]+", u.tone3):
                out.append(sub)
    return out
