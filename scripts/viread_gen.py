"""Deterministic rule-based Vietnamese phonetic guide (viRead) generator from Hanyu Pinyin.

Strict project rule:
- NEVER let an LLM free-write viRead; always generate deterministically from tone3 pinyin
  according to docs/pronunciation_rules.md.
- Do NOT alter rules after batch dataset generation without explicit user approval.
"""

from __future__ import annotations

import re

from scripts.pinyin_gen import generate_pinyin_tone3_list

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

# Initial -> Vietnamese onset mapping (docs/pronunciation_rules.md Section 2)
INITIAL_MAP: dict[str, str] = {
    "b": "p",
    "p": "ph",
    "m": "m",
    "f": "ph",
    "d": "t",
    "t": "th",
    "n": "n",
    "l": "l",
    "g": "c",      # switched to 'k' before e/ê/i in code
    "k": "kh",
    "h": "h",
    "j": "ch",
    "q": "ch'",
    "x": "x",
    "zh": "tr",
    "ch": "tr'",
    "sh": "s",
    "r": "r",
    "z": "ts",
    "c": "ts'",
    "s": "s",
    "y": "",
    "w": "",
    "": "",
}

# Vietnamese tone table: index 0=tone1(ngang), 1=tone2(sắc), 2=tone3(hỏi), 3=tone4(huyền), 4=tone5(ngang)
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

# Final -> (vietnamese_rime, vowel_index_to_mark)
# vowel_index_to_mark is the 0-based index within vietnamese_rime that receives the tone diacritic.
FINAL_MAP: dict[str, tuple[str, int]] = {
    # Simple vowels
    "a": ("a", 0),
    "o": ("ô", 0),
    "e": ("ơ", 0),
    "i": ("i", 0),
    "u": ("u", 0),
    "ü": ("uy", 1),
    "er": ("ơ", 0),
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
    "ie": ("iê", 1),
    "iao": ("iao", 1),
    "iu": ("iêu", 1),
    "ian": ("iên", 1),
    "in": ("in", 0),
    "iang": ("iang", 1),
    "ing": ("inh", 0),
    "iong": ("iung", 1),
    # u-group
    "ua": ("ua", 1),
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
    """Apply Vietnamese tone mark to rime[mark_idx]. Tone: 1..5."""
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

    # Detect tricky pronunciation warnings
    if initial in ("zh", "ch", "sh"):
        warns.append("zh/ch/sh (uốn lưỡi nhẹ)")
    elif initial == "r":
        warns.append("r (đọc nhẹ, không rung lưỡi)")
    elif initial in ("j", "q", "x"):
        warns.append("j/q/x (mặt lưỡi phẳng, q bật hơi)")
    elif initial in ("z", "c"):
        warns.append("z/c (đầu lưỡi chạm răng, c bật hơi)")
    if final.startswith("ü"):
        warns.append("ü (tròn môi như 'uy')")
    if final == "er":
        warns.append("er (cuốn lưỡi cuối âm)")

    # Special phonetic rimes
    if final == "i" and initial in _APICAL_INITIALS:
        rime, mark_idx = ("ư", 0)
    elif final == "o" and initial in _LABIAL_INITIALS:
        # Mandarin bo/po/mo/fo sounds like buo/puo/muo/fuo
        rime, mark_idx = ("ua", 1)
    elif final == "iou":
        # yǒu -> iẩu (whereas jiù/liù -> chiều/liều)
        rime, mark_idx = ("iâu", 1)
    elif final == "uo" and initial == "w":
        # wǒ -> ủa (tone mark on 'u' when no onset, matching spec example "ủa")
        rime, mark_idx = ("ua", 0)
    elif final == "un" and initial == "w":
        # wèn -> uần
        rime, mark_idx = ("uân", 1)
    elif final == "ui" and initial == "w":
        # wèi -> uầy
        rime, mark_idx = ("uây", 1)
    elif final in FINAL_MAP:
        rime, mark_idx = FINAL_MAP[final]
    else:
        # Fallback: preserve raw final safely
        rime, mark_idx = (final or "ơ", 0)

    onset = INITIAL_MAP.get(initial, "")
    # Vietnamese spelling rule: g -> k before i/e/ê, c otherwise
    if initial == "g" and rime and rime[0] in ("i", "e", "ê"):
        onset = "k"

    marked_rime = _apply_vi_tone(rime, mark_idx, tone)
    return f"{onset}{marked_rime}", warns


def generate_viread(zh_text: str) -> tuple[str, list[str]]:
    """Generate (viRead, viReadWarn) deterministically from Taiwan Traditional Chinese text."""
    # Split on clause punctuation first so 3rd-tone sandhi warning doesn't cross commas/periods
    clauses = re.split(r"[，。？！、；：,\.\?\!;:]", zh_text.strip())
    vi_tokens: list[str] = []
    warn_set: list[str] = []
    has_third_tone_pair = False

    for clause in clauses:
        if not clause.strip():
            continue
        tone3_tokens = generate_pinyin_tone3_list(clause)
        prev_tone = 0
        for tok in tone3_tokens:
            if _SLOT_RE.fullmatch(tok):
                vi_tokens.append(tok)
                prev_tone = 0
                continue
            if re.fullmatch(r"[A-Za-z0-9]+", tok) and not re.fullmatch(r"[a-züv]+[1-5]", tok.lower()):
                vi_tokens.append(tok.lower())
                prev_tone = 0
                continue

            _, _, tone = split_pinyin_syllable(tok)
            if prev_tone == 3 and tone == 3:
                has_third_tone_pair = True
            prev_tone = tone

            vi_syl, warns = syllable_to_viread(tok)
            vi_tokens.append(vi_syl)
            for w in warns:
                if w not in warn_set:
                    warn_set.append(w)

    if has_third_tone_pair:
        warn_set.append("biến điệu thanh 3 (hai thanh 3 liền nhau: chữ trước đọc gần thanh 2)")

    return " ".join(vi_tokens), warn_set
