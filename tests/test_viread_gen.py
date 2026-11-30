"""Unit tests for injective viRead generator, 3rd-tone spoken sandhi, numbers, and warnings."""

from __future__ import annotations

from collections import defaultdict

import pytest
from pypinyin import Style, lazy_pinyin
from pypinyin.pinyin_dict import pinyin_dict

from scripts.viread_gen import INITIAL_MAP, generate_viread, syllable_to_viread


# --- 1. Strict mathematical injectivity across ALL 21 initials AND ALL 415 Mandarin syllables ---
def test_all_21_initials_have_unique_symbols() -> None:
    consonant_initials = [k for k in INITIAL_MAP if k not in ("", "y", "w")]
    symbols = [INITIAL_MAP[k] for k in consonant_initials]
    assert len(consonant_initials) == 21
    assert len(set(symbols)) == 21, f"Duplicate initial symbols found: {symbols}"
    assert INITIAL_MAP["b"] == "p"
    assert INITIAL_MAP["p"] == "p'"
    assert INITIAL_MAP["f"] == "ph"
    assert INITIAL_MAP["sh"] == "sh"
    assert INITIAL_MAP["s"] == "s"


def test_global_injectivity_across_all_mandarin_syllables_and_tones() -> None:
    bases: set[str] = set()
    for codepoint in pinyin_dict.keys():
        for syl in lazy_pinyin(chr(codepoint), style=Style.TONE3, neutral_tone_with_five=True):
            base = syl[:-1] if syl and syl[-1].isdigit() else syl
            if base.replace("v", "").replace("u:", "").isalpha():
                bases.add(base)

    assert len(bases) >= 400
    for tone in ("1", "2", "3", "4"):
        buckets: defaultdict[str, list[str]] = defaultdict(list)
        for base in sorted(bases):
            vi, _ = syllable_to_viread(base + tone)
            buckets[vi].append(base + tone)
        collisions = {k: v for k, v in buckets.items() if len(v) > 1}
        assert collisions == {}, f"Injectivity collision at tone {tone}: {collisions}"


# --- 2. Syllable-level mapping tests (>= 55 cases) ---
@pytest.mark.parametrize(
    "tone3,expected_vi",
    [
        # Tones 1..5
        ("ma1", "ma"),
        ("ma2", "má"),
        ("ma3", "mả"),
        ("ma4", "mà"),
        ("ma5", "ma"),
        # p / p' / ph distinction (b / p / f)
        ("ba4", "pà"),
        ("pa4", "p'à"),
        ("fa1", "pha"),
        ("pi2", "p'í"),
        ("bi3", "pỉ"),
        ("fei1", "phây"),
        ("pei2", "p'ấy"),
        ("bei1", "pây"),
        # sh vs s distinction
        ("shi4", "shừ"),
        ("si4", "sừ"),
        ("shu1", "shu"),
        ("su1", "su"),
        ("shao3", "shảo"),
        ("sao3", "sảo"),
        # ua vs uo distinction
        ("gua4", "coà"),
        ("guo2", "cúa"),
        ("hua1", "hoa"),
        ("huo3", "hủa"),
        ("shua1", "shoa"),
        ("shuo1", "shua"),
        ("zuo2", "tsúa"),
        ("wo3", "ủa"),
        # e vs er distinction
        ("e4", "ờ"),
        ("er4", "ờr"),
        ("er2", "ớr"),
        # Other initials & finals
        ("da3", "tả"),
        ("ta1", "tha"),
        ("ni3", "nỉ"),
        ("lai2", "lái"),
        ("gei3", "cẩy"),
        ("kan4", "khàn"),
        ("hao3", "hảo"),
        ("ji4", "chì"),
        ("qing3", "ch'ỉnh"),
        ("xie4", "xiề"),
        ("zhe4", "trờ"),
        ("che1", "tr'ơ"),
        ("ren2", "rấn"),
        ("zai4", "tsài"),
        ("cong2", "ts'úng"),
        ("zhi1", "trư"),
        ("chi1", "tr'ư"),
        ("shi3", "shử"),
        ("ri4", "rừ"),
        ("zi4", "tsừ"),
        ("ci4", "ts'ừ"),
        ("si1", "sư"),
        ("qu4", "ch'uỳ"),
        ("ju2", "chuý"),
        ("xu1", "xuy"),
        ("nv3", "nuỷ"),
        ("lv4", "luỳ"),
        ("yu3", "uỷ"),
        ("yue4", "uyề"),
        ("yuan4", "uyền"),
        ("yun4", "uỳn"),
        ("kuai4", "khoài"),
        ("dui4", "tuầy"),
        ("wen4", "uần"),
        ("huang2", "hoáng"),
        ("tian1", "thiên"),
        ("jiu4", "chiều"),
        ("you3", "iẩu"),
        ("tong4", "thùng"),
        ("leng3", "lẩng"),
    ],
)
def test_syllable_to_viread_cases(tone3: str, expected_vi: str) -> None:
    vi, _ = syllable_to_viread(tone3)
    assert vi == expected_vi, f"{tone3} -> got '{vi}', expected '{expected_vi}'"


# --- 3. Real spoken 3rd-tone sandhi in viRead (all 8 user-specified test words!) ---
@pytest.mark.parametrize(
    "zh,expected_viread",
    [
        ("可以", "khớ ỉ"),
        ("老闆", "láo pản"),
        ("五百", "ú pải"),
        ("我想", "úa xiảng"),
        ("哪裡", "ná lỉ"),
        ("管理費", "coán lỉ phầy"),
        ("想請", "xiáng ch'ỉnh"),
        ("健保卡", "chiền páo khả"),
    ],
)
def test_viread_spoken_two_third_tone_sandhi(zh: str, expected_viread: str) -> None:
    vr, warns = generate_viread(zh)
    assert vr == expected_viread
    assert any("biến điệu thanh 3" in w for w in warns)


# --- 4. >=3 third tones flagged for reviewer, NOT auto-changed ---
def test_viread_three_third_tones_flagged_not_guessed() -> None:
    vr, warns = generate_viread("我想把頭髮剪短一點。")
    assert vr.startswith("ủa xiảng pả")
    assert any("chuỗi ≥3 thanh 3" in w for w in warns)


# --- 5. Full number reading in viRead (phone yāo, >=3 tone-3 flag on digits, 09xx 五五/九五/五九五) ---
@pytest.mark.parametrize(
    "zh,expected_viread,expected_flag_chain",
    [
        ("請幫我打119叫救護車！", "ch'ỉnh pang úa tả iao iao chiểu chiào chiều hù tr'ơ", None),
        ("我要打1955專線。", "ủa iào tả iao chiểu ủ ủ troan xiền", "九五五"),
        ("請幫我打110。", "ch'ỉnh pang úa tả iao iao lính", None),
        ("打112求救。", "tả iao iao ờr ch'iếu chiều", None),
        ("我要儲值500元。", "ủa iào tr'ủ trứ ú pải uyến", None),
        ("早上8:30。", "tsảo shàng pa tiển san shứ phân", None),
        # Mobile 09xx: 五五 (2 tone 3s -> sandhi), 九五 (2 tone 3s -> sandhi), 五九五 (3 tone 3s -> FLAGGED!)
        ("我的電話是0912-355-678。", "ủa tơ tiền hoà shừ lính chiểu iao ờr san ú ủ liều ch'i pa", None),
        ("我的電話是0951-234-678。", "ủa tơ tiền hoà shừ lính chiếu ủ iao ờr san sừ liều ch'i pa", None),
        ("我的電話是0912-595-678。", "ủa tơ tiền hoà shừ lính chiểu iao ờr ủ chiểu ủ liều ch'i pa", "五九五"),
        ("我的電話是0955-123-467。", "ủa tơ tiền hoà shừ lính chiểu ủ ủ iao ờr san sừ liều ch'i", "九五五"),
    ],
)
def test_viread_numbers_fully_spoken(
    zh: str, expected_viread: str, expected_flag_chain: str | None
) -> None:
    vr, warns = generate_viread(zh)
    assert vr == expected_viread
    if expected_flag_chain is not None:
        assert any(expected_flag_chain in w for w in warns), f"Expected '{expected_flag_chain}' in {warns}"
    else:
        assert not any("chuỗi ≥3 thanh 3" in w for w in warns), f"Unexpected >=3 chain warn in {warns}"


# --- 6. Slots & Taiwan pronunciation review flags ---
def test_viread_slots_and_taiwan_review_flag() -> None:
    vr, warns = generate_viread("我從昨天開始{body_part}痛。")
    assert vr == "ủa ts'úng tsúa thiên khai shử {body_part} thùng"
    assert any("z/c" in w for w in warns)

    _, tw_warns = generate_viread("請問這個便宜嗎？")
    assert any("cần người Đài xác nhận" in w and "這個" in w and "便宜" in w for w in tw_warns)
