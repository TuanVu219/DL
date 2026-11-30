"""Deterministic, injective Vietnamese phonetic guide (viRead) generator from Hanyu Pinyin.

Key guarantees:
1. 100% deterministic from code (never free-written by LLM).
2. Injective across all 21 initials AND all valid Mandarin base syllables:
   - b -> p, p -> p', f -> ph (zero collision!)
   - sh -> sh, s -> s (zero collision!)
   - ua -> oa, uo -> ua (zero collision!)
   - e -> ơ, er -> ơr (zero collision!)
3. Reflects real spoken 3rd-tone sandhi for exact 2-syllable chains (可以 -> khớ ỉ),
   and flags >=3-syllable tone-3 chains for human review instead of guessing.
4. Reads Arabic numbers fully (phone 1 -> iao, prices, quantities, dates & times).
5. Flags Taiwan-specific / neutral-tone candidate terms for Taiwanese reviewer confirmation.
"""

from __future__ import annotations

import re

from scripts.pinyin_gen import (
    apply_spoken_third_tone_sandhi,
    detect_polyphone_watchlist,
    detect_taiwan_pronunciation_review_terms,
    tokenize_to_standard_units,
)

_SLOT_RE = re.compile(r"^\{[a-z0-9_]+\}$")

# Ordered longest-first so zh/ch/sh match before z/c/s
INITIALS: tuple[str, ...] = (
    "zh", "ch", "sh",
    "b", "p", "m", "f",
    "d", "t", "n", "l",
    "g", "k", "h",
    "j", "q", "x",
    "r", "z", "c", "s",
    "y", "w",
)

# Strictly injective 21-initial -> Vietnamese onset map (no two initials share the same symbol)
INITIAL_MAP: dict[str, str] = {
    "b": "p",
    "p": "p'",
    "m": "m",
    "f": "ph",
    "d": "t",
    "t": "th",
    "n": "n",
    "l": "l",
    "g": "c",
    "k": "kh",
    "h": "h",
    "j": "ch",
    "q": "ch'",
    "x": "x",
    "zh": "tr",
    "ch": "tr'",
    "sh": "sh",
    "r": "r",
    "z": "ts",
    "c": "ts'",
    "s": "s",
    "y": "",
    "w": "",
    "": "",
}

# Tone index: 0=tone1(ngang), 1=tone2(sắc), 2=tone3(hỏi), 3=tone4(huyền), 4=tone5(ngang)
_VI_TONE_VOWELS: dict[str, tuple[str, str, str, str, str]] = {
    "a": ("a", "á", "ả", "à", "a"),
    "ă": ("ă", "ắ", "ẳ", "ằ", "ă"),
    "â": ("â", "ấ", "ẩ", "ầ", "â"),
    "e": ("e", "é", "ẻ", "è", "e"),
    "ê": ("ê", "ế", "ể", "ề", "ê"),
    "i": ("i", "í", "ỉ", "ì", "i"),
    "o": ("o", "ó", "ỏ", "ò", "o"),
    "ô": ("ô", "ố", "ổ", "ồ", "ô"),
    "ơ": ("ơ", "ớ", "ở", "ờ", "ơ"),
    "u": ("u", "ú", "ủ", "ù", "u"),
    "ư": ("ư", "ứ", "ử", "ừ", "ư"),
    "y": ("y", "ý", "ỷ", "ỳ", "y"),
}

# Strictly injective final -> (vietnamese_rime, vowel_index_to_mark)
FINAL_MAP: dict[str, tuple[str, int]] = {
    # Simple vowels
    "a": ("a", 0),
    "o": ("ô", 0),
    "e": ("ơ", 0),
    "ê": ("ê", 0),
    "i": ("i", 0),
    "u": ("u", 0),
    "ü": ("uy", 1),
    "er": ("ơr", 0),
    # a-group
    "ai": ("ai", 0),
    "ei": ("ây", 0),
    "ao": ("ao", 0),
    "ou": ("âu", 0),
    "an": ("an", 0),
    "en": ("ân", 0),
    "ang": ("ang", 0),
    "eng": ("âng", 0),
    "ong": ("ung", 0),
    # i-group
    "ia": ("ia", 1),
    "io": ("iô", 1),
    "ie": ("iê", 1),
    "iao": ("iao", 1),
    "iu": ("iêu", 1),
    "iou": ("iâu", 1),
    "ian": ("iên", 1),
    "in": ("in", 0),
    "iang": ("iang", 1),
    "ing": ("inh", 0),
    "iong": ("iung", 1),
    # u-group (ua -> oa vs uo -> ua are strictly distinct!)
    "ua": ("oa", 1),
    "uo": ("ua", 0),
    "uai": ("oai", 1),
    "ui": ("uây", 1),
    "uan": ("oan", 1),
    "un": ("uân", 1),
    "uang": ("oang", 1),
    "ueng": ("uâng", 1),
    # ü-group
    "üe": ("uyê", 2),
    "üan": ("uyên", 2),
    "ün": ("uyn", 1),
}

_APICAL_INITIALS = frozenset({"zh", "ch", "sh", "r", "z", "c", "s"})
_LABIAL_INITIALS = frozenset({"b", "p", "m", "f"})
_PALATAL_INITIALS = frozenset({"j", "q", "x"})


def _apply_vi_tone(rime: str, mark_idx: int, tone: int) -> str:
    t_idx = tone - 1 if 1 <= tone <= 5 else 4
    ch = rime[mark_idx]
    if ch not in _VI_TONE_VOWELS:
        return rime
    marked = _VI_TONE_VOWELS[ch][t_idx]
    return rime[:mark_idx] + marked + rime[mark_idx + 1 :]


def split_pinyin_syllable(tone3: str) -> tuple[str, str, int]:
    """Split tone3 syllable (e.g. 'lv4', 'zhong1', 'yue4') into (initial, canonical_final, tone)."""
    s = tone3.lower().replace("v", "ü").replace("u:", "ü")
    tone = 5
    if s and s[-1].isdigit():
        tone = int(s[-1])
        s = s[:-1]

    # Standalone nasal interjections (m, n, ng, hm, hng)
    if s in ("m", "n", "ng", "hm", "hng"):
        return "", s, tone

    initial = ""
    for cand in INITIALS:
        if s.startswith(cand):
            initial = cand
            break
    final = s[len(initial):]

    # Canonicalize y- and w- zero-initial orthography
    if initial == "y":
        if final in ("i", "in", "ing"):
            final = final
        elif final == "u":
            final = "ü"
        elif final == "ue":
            final = "üe"
        elif final == "uan":
            final = "üan"
        elif final == "un":
            final = "ün"
        elif final == "ou":
            final = "iou"
        elif final == "ong":
            final = "iong"
        elif final == "o":
            final = "io"
        elif not final.startswith("i"):
            final = "i" + final
    elif initial == "w":
        if final == "u":
            final = "u"
        elif final == "o":
            final = "uo"
        elif final == "ei":
            final = "ui"
        elif final == "en":
            final = "un"
        elif final == "eng":
            final = "ueng"
        elif not final.startswith("u"):
            final = "u" + final

    # Canonicalize j/q/x + u* -> ü*
    if initial in _PALATAL_INITIALS and final.startswith("u"):
        final = "ü" + final[1:]

    return initial, final, tone


def syllable_to_viread(tone3: str) -> tuple[str, list[str]]:
    """Convert a single tone3 syllable to (viRead_syllable, list_of_warnings)."""
    if _SLOT_RE.fullmatch(tone3):
        return tone3, []
    if re.fullmatch(r"[A-Za-z0-9]+", tone3) and not re.fullmatch(r"[a-züv]+[1-5]", tone3.lower()):
        return tone3.lower(), []

    initial, final, tone = split_pinyin_syllable(tone3)
    warns: list[str] = []

    if initial in ("zh", "ch", "sh"):
        warns.append("zh/ch/sh (uốn lưỡi nhẹ)")
    elif initial == "r":
        warns.append("r (đọc nhẹ, không rung lưỡi)")
    elif initial in ("j", "q", "x"):
        warns.append("j/q/x (mặt lưỡi phẳng, q bật hơi)")
    elif initial in ("z", "c"):
        warns.append("z/c (đầu lưỡi chạm răng, c bật hơi)")
    if initial == "p":
        warns.append("p' (bật hơi mạnh, phân biệt p của b và ph của f)")
    if final.startswith("ü"):
        warns.append("ü (tròn môi như 'uy')")
    if final == "er":
        warns.append("er (cuốn lưỡi cuối âm)")

    # Special phonetic rimes (all injective!)
    if final == "i" and initial in _APICAL_INITIALS:
        rime, mark_idx = ("ư", 0)
    elif final == "o" and initial in _LABIAL_INITIALS:
        # Mandarin bo/po/mo/fo sounds like buo/puo/muo/fuo; b/p/m/f never take uo/ua so 0 collision
        rime, mark_idx = ("ua", 0)
    elif final in FINAL_MAP:
        rime, mark_idx = FINAL_MAP[final]
    else:
        rime, mark_idx = (final or "ơ", 0)

    onset = INITIAL_MAP.get(initial, "")
    marked_rime = _apply_vi_tone(rime, mark_idx, tone)
    return f"{onset}{marked_rime}", warns


def generate_viread(
    zh_text: str,
    number_one_reading: str = "yao",
) -> tuple[str, list[str]]:
    """Generate (viRead, viReadWarn) deterministically from Taiwan Traditional Chinese text.

    - Applies real spoken 3rd-tone sandhi for exact 2-syllable chains.
    - Flags >=3-syllable tone-3 chains for human review (does not auto-decide).
    - Expands Arabic numbers using `number_one_reading` ('yao' default or 'yi').
    - Flags emergency hotlines (119, 110, 112, 1955) for Taiwanese reviewer confirmation.
    - Flags Taiwan-specific / neutral-tone candidate terms for Taiwanese reviewer confirmation.
    """
    units = tokenize_to_standard_units(zh_text, number_one_reading=number_one_reading)  # type: ignore[arg-type]
    spoken_units, changed_tone3, long_chains = apply_spoken_third_tone_sandhi(units)

    vi_tokens: list[str] = []
    warn_set: list[str] = []

    for u in spoken_units:
        if u.kind == "punct":
            continue
        if u.kind == "slot":
            vi_tokens.append(u.tone3)
            continue
        if u.kind == "raw":
            vi_tokens.append(u.tone3.lower())
            continue
        vi_syl, warns = syllable_to_viread(u.tone3)
        vi_tokens.append(vi_syl)
        for w in warns:
            if w not in warn_set:
                warn_set.append(w)

    if changed_tone3:
        warn_set.append("biến điệu thanh 3 (đã áp dụng cho cặp 2 thanh 3 liền nhau)")
    for chain in long_chains:
        warn_set.append(f"chuỗi ≥3 thanh 3 liên tiếp '{chain}' (cần người duyệt xác nhận)")

    hotline_hits = sorted(set(re.findall(r"(?<!\d)(?:119|110|112|1955)(?!\d)", zh_text)))
    if hotline_hits:
        warn_set.append(
            f"cần người Đài xác nhận cách đọc số ({', '.join(hotline_hits)}: yao vs yi; giọng zh-TW trình duyệt tự đọc chữ số, cần thử trên thiết bị thật)"
        )

    polyphones = detect_polyphone_watchlist(zh_text)
    if polyphones:
        warn_set.append(f"đa âm - cần người xác nhận ({', '.join(polyphones)})")

    tw_terms = detect_taiwan_pronunciation_review_terms(zh_text)
    if tw_terms:
        warn_set.append(
            "cần người Đài xác nhận thanh nhẹ/âm Đài: " + ", ".join(tw_terms)
        )

    return " ".join(vi_tokens), warn_set
