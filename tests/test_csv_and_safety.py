"""Programmatic tests for CSV integrity (UTF-8 BOM, column counts, quoting, empty fields),
app JSON array types (replies & zhAlternatives as real lists), and Tier-1 emergency safety lint.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.export_review_csv import CSV_COLUMNS
from scripts.taiwan_lint import TaiwanLintError, lint_emergency_safety, lint_phrase_records, lint_safety

CSV_PATH = Path("review/review_batch_01.csv")
JSON_PATH = Path("data/pilot_khan_cap.json")


def test_review_csv_utf8_bom_and_structure() -> None:
    raw_bytes = CSV_PATH.read_bytes()
    assert raw_bytes.startswith(b"\xef\xbb\xbf"), "CSV must be UTF-8 with BOM for Excel compatibility"

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))

    assert len(rows) == 51, f"Expected header + 50 rows, got {len(rows)}"
    header = rows[0]
    assert header == CSV_COLUMNS

    expected_cols = len(CSV_COLUMNS)
    for idx, row in enumerate(rows[1:], start=2):
        assert len(row) == expected_cols, f"Row {idx} has {len(row)} cols, expected {expected_cols}"
        # Reviewer-filled columns (tự nhiên, cần sửa, câu sửa) must remain empty in exact positions
        assert row[7] == ""
        assert row[8] == ""
        assert row[9] == ""

    # Confirm fields containing commas are properly quoted in raw text
    raw_text = raw_bytes.decode("utf-8-sig")
    assert '"Tôi ' in raw_text or ',"' in raw_text


def test_app_json_arrays_and_review_state() -> None:
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    phrases = data["phrases"]
    assert len(phrases) == 50
    for p in phrases:
        assert isinstance(p["replies"], list), f"{p['id']} replies must be a JSON array"
        assert len(p["replies"]) >= 1, f"{p['id']} replies must not be empty"
        for rep in p["replies"]:
            assert isinstance(rep, dict)
            assert isinstance(rep["zh"], str) and rep["zh"]
            assert isinstance(rep["vi"], str) and rep["vi"]
            assert isinstance(rep["pinyin"], str) and rep["pinyin"]
        assert isinstance(p["zhAlternatives"], list), f"{p['id']} zhAlternatives must be a JSON array"
        assert p["reviewed"] is False, f"{p['id']} must stay reviewed=False until native TW review"
        assert p["reviewerType"] == "ai_review"


@pytest.mark.parametrize(
    "bad_zh",
    [
        "請幫忙抓住他！",
        "請抓緊他，不要讓他刪掉照片！",
        "好，大家幫忙圍住他！",
        "快攔住那個人！",
        "我被侵犯了，請不要讓那個人走！",
        "大家幫忙制伏他！",
    ],
)
def test_emergency_safety_lint_blocks_physical_intervention(bad_zh: str) -> None:
    errs = lint_emergency_safety(bad_zh, field="zh", phrase_id="test-001")
    assert errs, f"Expected Tier-1 safety violation for: {bad_zh}"
    assert all(e.severity == "error" and e.rule == "emergency_physical_intervention" for e in errs)

    rec = {
        "id": "emg-005-099",
        "category": "khan-cap",
        "vi": "Xin giúp tôi!",
        "zh": "有人騷擾我，請幫我報警！",
        "zhAlternatives": [],
        "replies": [{"zh": bad_zh, "vi": "Tôi sẽ gọi cảnh sát giúp bạn."}],
    }
    with pytest.raises(TaiwanLintError, match="emergency_physical_intervention"):
        lint_phrase_records([rec], fail_on_error=True)


def test_emergency_safety_lint_allows_calling_police_and_security() -> None:
    safe_zh = "我被侵犯了，請幫我報警或找保全！"
    assert lint_emergency_safety(safe_zh) == []
    safe_reply = "別怕，我馬上幫你報警並通知站務人員！"
    assert lint_emergency_safety(safe_reply) == []


def test_emergency_json_official_sources_schema() -> None:
    emg_path = Path("data/emergency.json")
    data = json.loads(emg_path.read_text(encoding="utf-8"))
    hotlines = {h["number"]["value"]: h for h in data["hotlines"]}
    assert set(hotlines.keys()) == {"110", "119", "112", "1955", "113", "1990", "165"}
    allowed_scopes = {"khẩn cấp", "lao động", "bạo lực xâm hại", "sinh hoạt", "lừa đảo"}
    for num, h in hotlines.items():
        assert h["scope"] in allowed_scopes, f"Invalid scope for {num}"
        for field in ("number", "hours", "supportedLanguages"):
            entry = h[field]
            assert set(entry.keys()) == {"value", "sourceUrl", "checkedAt", "note"}
            if entry["value"] is not None:
                assert entry["sourceUrl"] and ".gov.tw" in entry["sourceUrl"], f"Non-official source for {num}.{field}"
    # 1990 languages were not directly readable from official page -> MUST remain null (never guessed!)
    assert hotlines["1990"]["supportedLanguages"]["value"] is None


@pytest.mark.parametrize(
    ("category", "bad_text", "expected_rule"),
    [
        ("kham-benh", "發燒可以吃普拿疼退燒。", "medical_drug_name"),
        ("kham-benh", "請吃500毫克，一天三次。", "medical_dosage"),
        ("kham-benh", "你得了急性腸胃炎。", "medical_diagnosis"),
        ("kham-benh", "血壓正常就把藥停掉吧。", "medical_treatment_advice"),
        ("kham-benh", "懷孕了建議墮胎比較好。", "medical_pregnancy_advice"),
        ("kham-benh", "我想割腕自殺。", "medical_self_harm"),
        ("cong-viec", "我們去打老闆討薪水。", "labor_threat_or_violence"),
        ("cong-viec", "不如直接逃跑離開工廠。", "labor_advise_abscond"),
        ("cong-viec", "1955保證一定會幫你拿回錢。", "labor_promise_outcome"),
        ("nha-o", "1955會直接安排你免費住進庇護所。", "unverified_agency_promise"),
    ],
)
def test_expanded_tier1_safety_lint_all_categories(category: str, bad_text: str, expected_rule: str) -> None:
    errs = lint_safety(bad_text, category=category, field="zh", phrase_id="test-safe")
    assert any(e.rule == expected_rule and e.severity == "error" for e in errs), (
        f"Expected {expected_rule} for ({category}, {bad_text}), got {errs}"
    )


def test_medical_safety_lint_allows_symptom_descriptions_and_questions() -> None:
    safe_samples = [
        "醫生，我發燒三天了，喉嚨很痛。",
        "請問這個藥要飯前還是飯後吃？",
        "我懷孕了，請問可以照X光嗎？",
        "我覺得很焦慮，最近睡不著。",
    ]
    for s in safe_samples:
        assert lint_safety(s, category="kham-benh") == []
