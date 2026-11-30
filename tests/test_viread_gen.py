"""Unit tests for deterministic viRead phonetic guide generator (>= 50 test cases)."""

from __future__ import annotations

import pytest

from scripts.viread_gen import generate_viread, syllable_to_viread


@pytest.mark.parametrize(
    "tone3,expected_vi",
    [
        # Tones 1..5 on 'ma'
        ("ma1", "ma"),
        ("ma2", "má"),
        ("ma3", "mả"),
        ("ma4", "mà"),
        ("ma5", "ma"),
        # Initials b/p/m/f/d/t/n/l/g/k/h
        ("ba4", "pà"),
        ("pa4", "phà"),
        ("fa1", "pha"),
        ("da3", "tả"),
        ("ta1", "tha"),
        ("ni3", "nỉ"),
        ("lai2", "lái"),
        ("gei3", "cẩy"),
        ("kan4", "khàn"),
        ("hao3", "hảo"),
        # Hard initials j/q/x, zh/ch/sh/r, z/c/s
        ("ji4", "chì"),
        ("qing3", "ch'ỉnh"),
        ("xie4", "xiề"),
        ("zhe4", "trờ"),
        ("che1", "tr'ơ"),
        ("shi4", "sừ"),
        ("ren2", "rấn"),
        ("zai4", "tsài"),
        ("cong2", "ts'úng"),
        ("si4", "sừ"),
        # Apical -i vs regular -i
        ("zhi1", "trư"),
        ("chi1", "tr'ư"),
        ("shi3", "sử"),
        ("ri4", "rừ"),
        ("zi4", "tsừ"),
        ("ci4", "ts'ừ"),
        ("si1", "sư"),
        # Finals: ü-group, u-group, i-group, a-group
        ("qu4", "ch'uỳ"),
        ("ju2", "chuý"),
        ("xu1", "xuy"),
        ("nv3", "nuỷ"),
        ("lv4", "luỳ"),
        ("yu3", "uỷ"),
        ("yue4", "uyề"),
        ("yuan4", "uyền"),
        ("yun4", "uỳn"),
        ("wo3", "ủa"),
        ("zuo2", "tsúa"),
        ("guo2", "cúa"),
        ("gua4", "cuà"),
        ("kuai4", "khoài"),
        ("dui4", "tuầy"),
        ("wen4", "uần"),
        ("huang2", "hoáng"),
        ("tian1", "thiên"),
        ("jiu4", "chiều"),
        ("you3", "iẩu"),
        ("tong4", "thùng"),
        ("leng3", "lẩng"),
        ("er4", "ờ"),
    ],
)
def test_syllable_to_viread_55_cases(tone3: str, expected_vi: str) -> None:
    vi, _ = syllable_to_viread(tone3)
    assert vi == expected_vi, f"{tone3} -> got '{vi}', expected '{expected_vi}'"


@pytest.mark.parametrize(
    "zh,expected_viread,expected_warn_substr",
    [
        ("你好", "nỉ hảo", "biến điệu thanh 3"),
        ("我從昨天開始{body_part}痛。", "ủa ts'úng tsúa thiên khai sử {body_part} thùng", "z/c"),
        ("請幫我打119叫救護車！", "ch'ỉnh pang ủa tả 119 chiào chiều hù tr'ơ", "j/q/x"),
        ("請問垃圾車幾點來？", "ch'ỉnh uần lờ sờ tr'ơ chỉ tiển lái", "zh/ch/sh"),
        ("我沒洗頭髮。", "ủa mấy xỉ thấu phà", "j/q/x"),
        ("不好意思，請問捷運站怎麼走？", "pù hảo ì sư ch'ỉnh uần chiế uỳn tràn tsẩn mơ tsẩu", "ü"),
        ("我明天要去看醫生。", "ủa mính thiên iào ch'uỳ khàn i sâng", "ü"),
        ("謝謝你，不用客氣。", "xiề xiê nỉ pú iùng khờ ch'i", "j/q/x"),
    ],
)
def test_sentence_viread_and_warnings(
    zh: str, expected_viread: str, expected_warn_substr: str
) -> None:
    vr, warns = generate_viread(zh)
    assert vr == expected_viread
    assert any(expected_warn_substr in w for w in warns), f"Expected '{expected_warn_substr}' in {warns}"
