"""Pinyin generator with Taiwan pronunciation & polyphone handling.

Preserves {slot} placeholders and produces clean, accented pinyin.
"""

from __future__ import annotations

import re
from pypinyin import Style, load_phrases_dict, pinyin

# Taiwan-authentic & common polyphone phrase overrides
TAIWAN_PHRASES_PINYIN: dict[str, list[list[str]]] = {
    "垃圾": [["lè"], ["sè"]],
    "垃圾車": [["lè"], ["sè"], ["chē"]],
    "垃圾分類": [["lè"], ["sè"], ["fēn"], ["lèi"]],
    "垃圾桶": [["lè"], ["sè"], ["tǒng"]],
    "垃圾袋": [["lè"], ["sè"], ["dài"]],
    "銀行": [["yín"], ["háng"]],
    "便宜": [["pián"], ["yí"]],
    "不便宜": [["bù"], ["pián"], ["yí"]],
    "不得了": [["bù"], ["dé"], ["liǎo"]],
    "得去": [["děi"], ["qù"]],
    "得看": [["děi"], ["kàn"]],
    "空房間": [["kōng"], ["fáng"], ["jiān"]],
    "玩得": [["wán"], ["de"]],
    "貴得": [["guì"], ["de"]],
    "方便": [["fāng"], ["biàn"]],
    "什麼": [["shén"], ["me"]],
    "怎麼": [["zěn"], ["me"]],
    "頭髮": [["tóu"], ["fǎ"]],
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
    "了解": [["liǎo"], ["jiě"]],
    "得了": [["dé"], ["le"]],
    "覺得": [["jué"], ["de"]],
    "記得": [["jì"], ["de"]],
    "聽得懂": [["tīng"], ["de"], ["dǒng"]],
    "聽不懂": [["tīng"], ["bù"], ["dǒng"]],
    "看得懂": [["kàn"], ["de"], ["dǒng"]],
    "不行": [["bù"], ["xíng"]],
    "行李": [["xíng"], ["lǐ"]],
    "星期": [["xīng"], ["qí"]],
    "研究": [["yán"], ["jiù"]],
    "企業": [["qì"], ["yè"]],
    "告訴": [["gào"], ["sù"]],
    "謝謝": [["xiè"], ["xie"]],
    "東西": [["dōng"], ["xi"]],
    "關係": [["guān"], ["xì"]],
    "沒關係": [["méi"], ["guān"], ["xì"]],
    "意思": [["yì"], ["si"]],
    "不好意思": [["bù"], ["hǎo"], ["yì"], ["si"]],
    "朋友": [["péng"], ["you"]],
    "醫院": [["yī"], ["yuàn"]],
    "醫生": [["yī"], ["shēng"]],
    "一樣": [["yí"], ["yàng"]],
    "一下": [["yí"], ["xià"]],
    "一點": [["yì"], ["diǎn"]],
    "一起": [["yì"], ["qǐ"]],
    "不會": [["bú"], ["huì"]],
    "不要": [["bú"], ["yào"]],
    "不用": [["bú"], ["yòng"]],
    "不錯": [["bú"], ["cuò"]],
    "不是": [["bú"], ["shì"]],
    "對不起": [["duì"], ["bù"], ["qǐ"]],
    "請問": [["qǐng"], ["wèn"]],
    "麻煩": [["má"], ["fan"]],
}

load_phrases_dict(TAIWAN_PHRASES_PINYIN)

_SLOT_RE = re.compile(r"(\{[a-z0-9_]+\})")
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


def _segment_pinyin(segment: str) -> str:
    if not segment:
        return ""
    segment = re.sub(r"\s+([，。？！、：；……])", r"\1", segment)
    syllables = pinyin(segment, style=Style.TONE, heteronym=False, errors="default")
    tokens: list[str] = []
    for item in syllables:
        tok = item[0].strip()
        if not tok:
            continue
        if tok in _PUNCT_MAP:
            mapped = _PUNCT_MAP[tok]
            if tokens:
                tokens[-1] = tokens[-1] + mapped
            else:
                tokens.append(mapped)
        else:
            # Replace any embedded fullwidth punctuation inside mixed tokens
            for fw, asc in _PUNCT_MAP.items():
                tok = tok.replace(fw, asc)
            tokens.append(tok)
    result = " ".join(tokens)
    result = re.sub(r"\s+([,\.\?\!:;\)])", r"\1", result)
    result = re.sub(r"\(\s+", "(", result)
    result = re.sub(r"\s+", " ", result).strip()
    return result


def generate_pinyin(zh_text: str) -> str:
    """Generate accented pinyin for Taiwan Traditional Chinese text, preserving {slots}."""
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
    # Capitalize first alphabetic character if not starting with a slot
    if joined and not joined.startswith("{"):
        joined = joined[0].upper() + joined[1:]
    return joined
