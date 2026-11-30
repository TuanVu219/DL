"""Standard Hanyu Pinyin generator with Taiwan pronunciation & systematic tone sandhi.

Conventions (documented in docs/pronunciation_rules.md):
1. Records tone sandhi for 不 (bù -> bú before tone 4) and 一 (yī -> yí before tone 4;
   yī -> yì before tone 1/2/3), while preserving yī in ordinals (第一), dates/days
   (一月, 星期一, 禮拜一, 週一, 一號, 初一), numbers/counting (一一九, 一二三), and standalone.
2. Does NOT record 3rd-tone sandhi in pinyin orthography (你好 stays Nǐ hǎo).
3. Applies documented neutral-tone conventions for particles and common disyllabic words
   (謝謝, 便宜, 東西, 麻煩, 朋友, 不好意思, 衣服, 時候, 舒服, etc.).
4. Preserves {slot} placeholders verbatim.
"""

from __future__ import annotations

import re
from pypinyin import Style, load_phrases_dict, pinyin

# --- Phrase overrides (tone3 format for pypinyin; tone sandhi for 一/不 is applied algorithmically) ---
TAIWAN_PHRASES_PINYIN: dict[str, list[list[str]]] = {
    # Taiwan-authentic readings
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
    # Documented neutral-tone disyllabic words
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
    "一個": [["yí"], ["gè"]],
}

load_phrases_dict(TAIWAN_PHRASES_PINYIN)

_SLOT_RE = re.compile(r"(\{[a-z0-9_]+\})")
_CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")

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

_TONE_MARKS: dict[str, tuple[str, str, str, str]] = {
    "a": ("ā", "á", "ǎ", "à"),
    "e": ("ē", "é", "ě", "è"),
    "i": ("ī", "í", "ǐ", "ì"),
    "o": ("ō", "ó", "ǒ", "ò"),
    "u": ("ū", "ú", "ǔ", "ù"),
    "ü": ("ǖ", "ǘ", "ǚ", "ǜ"),
}

_DIGIT_CHARS = frozenset("零〇○一二三四五六七八九十百千萬兩0123456789")
_YI_KEEP_PREV_CHARS = frozenset("第初週周統專唯之萬零〇○一二三四五六七八九十百千")
_YI_KEEP_NEXT_CHARS = frozenset("月號樓樓層路零〇○一二三四五六七八九十、到至或")
_YI_KEEP_PREV_TWO = frozenset({"星期", "禮拜", "統一", "萬分"})


def tone3_to_tone_mark(syllable: str) -> str:
    """Convert numbered pinyin (e.g. 'lv4', 'ni3', 'xie5') to diacritic tone mark ('lǜ', 'nǐ', 'xie')."""
    s = syllable.replace("v", "ü").replace("u:", "ü")
    if not s or not s[-1].isdigit():
        return s
    tone = int(s[-1])
    base = s[:-1]
    if tone not in (1, 2, 3, 4):
        return base

    # Standard Hanyu Pinyin tone placement rule:
    # 1. 'a' or 'e' always takes the tone mark
    for vowel in ("a", "e"):
        if vowel in base:
            return base.replace(vowel, _TONE_MARKS[vowel][tone - 1], 1)
    # 2. 'ou' -> mark on 'o'
    if "ou" in base:
        return base.replace("o", _TONE_MARKS["o"][tone - 1], 1)
    # 3. Otherwise mark the LAST vowel (handles 'iu'->u, 'ui'->i, 'ü'->ü, single vowels)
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
    """Return True when 一 must stay first tone (yī): ordinals, dates, days, numbers, standalone."""
    n = len(chars)
    # Standalone or end of clause / followed by non-CJK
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
    # Pattern "一 + <punct>" already covered by non-CJK check above
    return False


def _apply_yi_bu_sandhi(chars: list[str], tone3_list: list[str]) -> list[str]:
    """Apply standard Hanyu Pinyin tone sandhi for 不 and 一 (NO 3rd-tone sandhi)."""
    result = list(tone3_list)
    n = len(chars)
    for i, ch in enumerate(chars):
        if ch == "不":
            # Respect explicit neutral-tone 'bu5' (e.g. 對不起 duì bu qǐ)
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
                    # Before neutral tone (e.g. 一個 handled as gè/4; fallback yī if unknown)
                    result[i] = "yi2" if chars[i + 1] in ("個", "下", "樣") else "yi4"
    return result


def _segment_to_tone3_tokens(segment: str) -> list[tuple[str, str]]:
    """Return aligned (original_unit, tone3_or_raw) tokens for a non-slot Chinese segment."""
    segment = re.sub(r"\s+([，。？！、：；……])", r"\1", segment)
    # Build character-level list for CJK runs and preserve non-CJK runs cleanly
    tokens: list[tuple[str, str]] = []
    # Split into CJK chunks vs non-CJK chunks so pypinyin aligns 1:1 on CJK chunks
    for m in re.finditer(r"[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+", segment):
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
                    tokens.append((c, s))
            else:
                for s in syls:
                    tokens.append((s, s))
        else:
            tokens.append((chunk, chunk))
    return tokens


def generate_pinyin_tone3_list(zh_text: str) -> list[str]:
    """Return list of tone3 syllables / {slot} tokens (used by deterministic viRead engine)."""
    out: list[str] = []
    for part in _SLOT_RE.split(zh_text.strip()):
        if not part:
            continue
        if _SLOT_RE.fullmatch(part):
            out.append(part)
            continue
        for orig, tok in _segment_to_tone3_tokens(part):
            if _CJK_CHAR_RE.fullmatch(orig):
                out.append(tok)
            else:
                # Preserve meaningful ASCII/number tokens like 119, 1955, YouBike, MRT
                for sub in re.findall(r"[A-Za-z0-9]+", orig):
                    out.append(sub)
    return out


def _segment_pinyin(segment: str) -> str:
    if not segment:
        return ""
    tokens: list[str] = []
    for orig, tok in _segment_to_tone3_tokens(segment):
        if _CJK_CHAR_RE.fullmatch(orig):
            tokens.append(tone3_to_tone_mark(tok))
        else:
            # Map punctuation & keep spaces / numbers / Latin clean
            cleaned = tok
            for fw, asc in _PUNCT_MAP.items():
                cleaned = cleaned.replace(fw, asc)
            cleaned = cleaned.strip()
            if not cleaned:
                continue
            if cleaned in (",", ".", "?", "!", ":", ";", ")", "..."):
                if tokens:
                    tokens[-1] = tokens[-1] + cleaned
                else:
                    tokens.append(cleaned)
            else:
                tokens.append(cleaned)
    result = " ".join(tokens)
    result = re.sub(r"\s+([,\.\?\!:;\)])", r"\1", result)
    result = re.sub(r"\(\s+", "(", result)
    result = re.sub(r"\s+", " ", result).strip()
    return result


def generate_pinyin(zh_text: str) -> str:
    """Generate accented standard Hanyu Pinyin for Taiwan Traditional Chinese text."""
    parts = _SLOT_RE.split(zh_text.strip())
    out_parts: list[str] = []
    for part in parts:
        if not part:
            continue
        if _SLOT_RE.fullmatch(part):
            out_parts.append(part)
        else:
            py = _segment_pinyin(part)
            if py:
                out_parts.append(py)
    joined = " ".join(out_parts)
    joined = re.sub(r"\s+([,\.\?\!:;])", r"\1", joined)
    joined = re.sub(r"\s+", " ", joined).strip()
    if joined and not joined.startswith("{"):
        joined = joined[0].upper() + joined[1:]
    # Capitalize start of a new sentence after '.', '?', '!'
    joined = re.sub(
        r"([\.\?\!]\s+)([^\s\{])",
        lambda m: m.group(1) + m.group(2).upper(),
        joined,
    )
    return joined
