"""Unit tests for hard code checks (CJK in vi, replies retry, >=3-digit numbers,
unverified entity lint, 臺->台 unification, and numberOneReading 'yao' vs 'yi').
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from scripts.number_reading import read_phone_digits
from scripts.pilot_generate import (
    _validate_emergency_constraints,
    enrich_raw_llm_item,
    generate_pilot_100,
)
from scripts.pinyin_gen import generate_pinyin, generate_spoken_pinyin
from scripts.slot_render import load_slots_data
from scripts.taiwan_lint import (
    TaiwanLintError,
    detect_unverified_entities,
    extract_numbers_3plus,
    has_cjk,
    lint_phrase_records,
    lint_taiwan_text,
    normalize_to_taiwan,
)
from scripts.viread_gen import generate_viread


def test_cjk_in_vi_rejected() -> None:
    assert has_cjk("Tôi bị mất 居留證 (ARC)!")
    assert not has_cjk("Tôi bị mất thẻ cư trú (ARC)!")
    assert _validate_emergency_constraints("khan-cap", "Tôi mất thẻ 健保 (BHYT)", "我的健保卡丟了！") == "cjk_in_vi"

    rec = {
        "id": "emg-001-001",
        "vi": "Tôi bị mất 居留證 (ARC)!",
        "zh": "我的居留證丟了！",
        "replies": [{"zh": "我幫你報警。", "vi": "Tôi giúp bạn báo cảnh sát."}],
    }
    with pytest.raises(TaiwanLintError, match="cjk_in_vi"):
        lint_phrase_records([rec], fail_on_error=True)


def test_tai_unification_normalize_and_lint() -> None:
    assert normalize_to_taiwan("駐臺北越南辦事處") == "駐台北越南辦事處"
    errs = [v for v in lint_taiwan_text("我住在臺北。") if v.severity == "error"]
    assert any(v.rule == "tai_variant" and v.found == "臺" for v in errs)
    # Allowed only when explicitly flagged as official Phase E agency text
    errs_official = [v for v in lint_taiwan_text("駐臺北辦事處", allow_official_tai=True) if v.severity == "error"]
    assert not any(v.rule == "tai_variant" for v in errs_official)


def test_number_3plus_adjacent_to_cjk() -> None:
    assert extract_numbers_3plus("請幫我打1955申訴！") == ["1955"]
    assert extract_numbers_3plus("請打110和119！") == ["110", "119"]
    assert extract_numbers_3plus("我的電話是0912-345-678。") == ["0912-345-678"]
    # Emergency constraint rejects disallowed >=3-digit numbers even glued to CJK
    assert _validate_emergency_constraints("khan-cap", "Gọi 113 giúp tôi", "請幫我打113專線！") == "disallowed_phone_or_number:113"
    assert _validate_emergency_constraints("khan-cap", "Gọi 1955 giúp tôi", "請幫我打1955申訴！") is None


def test_unverified_entity_lint() -> None:
    assert "路易莎" in detect_unverified_entities("我們進去路易莎超商裡面躲一下。")
    assert any("辦事處" in e for e in detect_unverified_entities("請幫我聯絡駐台北越南經濟文化辦事處！"))
    assert "社會局" in detect_unverified_entities("我幫你聯絡社會局或1955安置。")
    # Generic terms MUST NOT trigger false positives
    assert detect_unverified_entities("我們去便利商店或警察局，也可以去醫院和派出所。") == []


def test_number_one_reading_yao_vs_yi() -> None:
    assert read_phone_digits("119", number_one_reading="yao") == ["yao1", "yao1", "jiu3"]
    assert read_phone_digits("119", number_one_reading="yi") == ["yi1", "yi1", "jiu3"]

    py_yao = generate_pinyin("請打119！", number_one_reading="yao")
    py_yi = generate_pinyin("請打119！", number_one_reading="yi")
    assert "yāo yāo jiǔ" in py_yao
    assert "yī yī jiǔ" in py_yi

    spk_yi, _ = generate_spoken_pinyin("請打119！", number_one_reading="yi")
    assert spk_yi is not None and "yī yī jiǔ" in spk_yi

    vr_yao, warns_yao = generate_viread("請打1955！", number_one_reading="yao")
    vr_yi, warns_yi = generate_viread("請打1955！", number_one_reading="yi")
    assert "iao chiểu ủ ủ" in vr_yao
    assert "i chiểu ủ ủ" in vr_yi
    assert any("cần người Đài xác nhận" in w and "1955" in w for w in warns_yao)
    assert any("cần người Đài xác nhận" in w and "1955" in w for w in warns_yi)


def test_enrich_rejects_malformed_replies() -> None:
    slots_catalog = load_slots_data()
    bad_raw = {
        "vi": "Cháy rồi! Mau gọi 119!",
        "zh": "失火了！請快打119！",
        "replies": ["我立刻打119！"],  # plain string instead of {zh, vi}
    }
    with pytest.raises(ValueError, match="Malformed reply"):
        enrich_raw_llm_item(
            bad_raw,
            cat_slug="khan-cap",
            sub_slug="hoa-hoan-dong-dat-bao",
            seq=1,
            model_name="mock",
            slots_catalog=slots_catalog,
        )


def test_generate_retries_malformed_replies_up_to_2_times(tmp_path: Path) -> None:
    class FakeConfig:
        model = "fake-model"

    class FakeClient:
        config = FakeConfig()

        def __init__(self) -> None:
            self.calls = 0

        def chat_json(self, system_prompt: str, user_prompt: str, **kwargs: Any) -> dict[str, Any]:
            self.calls += 1
            if self.calls < 3:
                return {
                    "items": [
                        {
                            "vi": "Cháy rồi! Mau gọi 119!",
                            "zh": "失火了！請快打119！",
                            "replies": ["我立刻打119！"],
                        }
                    ]
                }
            return {
                "items": [
                    {
                        "vi": "Cháy rồi! Mau gọi 119!",
                        "zh": "失火了！請快打119！",
                        "replies": [{"zh": "我立刻打119！", "vi": "Tôi gọi 119 ngay!"}],
                    }
                ]
            }

    # Test with a single-subcat patch
    import scripts.pilot_generate as pg

    orig_plan = pg.PILOT_100_PLAN
    try:
        pg.PILOT_100_PLAN = [("khan-cap", "hoa-hoan-dong-dat-bao", 1, [])]
        fake = FakeClient()
        ds, remaining, rejected = generate_pilot_100(
            fake,  # type: ignore[arg-type]
            out_path=tmp_path / "out.json",
            categories=("khan-cap",),
            max_reply_retries=2,
        )
        assert fake.calls == 3  # 1 initial + 2 retries
        assert not remaining
        assert len(ds.phrases) == 1
        assert ds.phrases[0].replies[0].vi == "Tôi gọi 119 ngay!"
        assert ds.meta.numberOneReading == "yao"
        assert not rejected
    finally:
        pg.PILOT_100_PLAN = orig_plan
