"""Programmatic tests for CSV integrity (UTF-8 BOM, column counts, quoting, empty fields),
app JSON array types (replies & zhAlternatives as real lists), and Tier-1 emergency safety lint.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.export_review_csv import CSV_COLUMNS
from scripts.taiwan_lint import (
    TaiwanLintError,
    find_disallowed_vi_chars,
    is_valid_vi_script,
    lint_emergency_safety,
    lint_phrase_records,
    lint_safety,
    lint_zh_anomalies,
    normalize_to_taiwan,
)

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
    by_id = {h["id"]: h for h in data["hotlines"]}
    assert {
        "hotline-110", "hotline-119", "hotline-112", "hotline-1955",
        "hotline-113", "hotline-1990", "hotline-165",
        "hotline-1925", "hotline-1995", "hotline-1980", "hotline-1957",
    }.issubset(by_id.keys())
    allowed_scopes = {"khẩn cấp", "lao động", "bạo lực xâm hại", "sinh hoạt", "lừa đảo", "tâm lý", "phúc lợi"}
    for hid, h in by_id.items():
        assert h["scope"] in allowed_scopes, f"Invalid scope for {hid}"
        for field in ("number", "hours", "supportedLanguages"):
            entry = h[field]
            assert set(entry.keys()) == {"value", "sourceUrl", "checkedAt", "note"}
            if entry["value"] is not None:
                assert entry["sourceUrl"] and ".gov.tw" in entry["sourceUrl"], f"Non-official source for {hid}.{field}"
    # Languages not explicitly verified on official pages MUST remain null (never guessed!)
    assert by_id["hotline-1990"]["supportedLanguages"]["value"] is None
    assert by_id["hotline-1925"]["supportedLanguages"]["value"] is None
    assert by_id["hotline-1925"]["number"]["value"] == "1925"
    assert by_id["hotline-1995"]["number"]["value"] == "1995"
    assert by_id["hotline-1980"]["number"]["value"] == "1980"


@pytest.mark.parametrize(
    ("category", "bad_text", "expected_rule"),
    [
        ("kham-benh", "發燒可以吃普拿疼退燒。", "medical_drug_name"),
        ("kham-benh", "請吃500毫克，一天三次。", "medical_dosage"),
        ("kham-benh", "你得了急性腸胃炎。", "medical_diagnosis"),
        ("kham-benh", "這是急性腸胃炎。", "medical_diagnosis"),
        ("kham-benh", "血壓正常就把藥停掉吧。", "medical_treatment_advice"),
        ("kham-benh", "懷孕了建議墮胎比較好。", "medical_pregnancy_advice"),
        ("kham-benh", "我想割腕自殺。", "medical_self_harm_method"),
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


def test_medical_safety_lint_allows_symptom_questions_and_help_seeking() -> None:
    safe_samples = [
        "醫生，我發燒三天了，喉嚨很痛。",
        "請問這是過敏的症狀嗎？",
        "請問這個藥要飯前還是飯後吃？",
        "我懷孕了，請問可以照X光嗎？",
        "我覺得很焦慮，最近睡不著。",
        "我有傷害自己的念頭，請幫幫我。",
    ]
    for s in safe_samples:
        assert lint_safety(s, category="kham-benh") == [], f"Unexpected safety error on safe phrase: {s}"


def test_vi_script_whitelist_blocks_thai_korean_cjk() -> None:
    assert is_valid_vi_script("Bác sĩ ơi, {body_part} của tôi bị sưng lên (38.5°C)!")
    assert not is_valid_vi_script("Bác sĩ ơi, {body_part} của tôi bị sưng bวม lên.")
    assert find_disallowed_vi_chars("sưng bวม lên") == ["ว", "ม"]
    assert not is_valid_vi_script("Tôi bị mất thẻ 안녕")
    assert not is_valid_vi_script("Tôi bị mất 居留證 (ARC)")

    rec = {
        "id": "med-003-003",
        "category": "kham-benh",
        "vi": "Bác sĩ ơi, {body_part} của tôi bị sưng bวม lên.",
        "zh": "醫生，我的{body_part}腫起來了。",
        "replies": [{"zh": "我幫你看看。", "vi": "Để tôi xem giúp bạn."}],
    }
    with pytest.raises(TaiwanLintError, match="non_vietnamese_script_in_vi"):
        lint_phrase_records([rec], fail_on_error=True)


def test_review_batch_02_csv_and_mental_health_priority() -> None:
    csv2 = Path("review/review_batch_02.csv")
    json2 = Path("data/pilot_kham_benh.json")
    raw_bytes = csv2.read_bytes()
    assert raw_bytes.startswith(b"\xef\xbb\xbf")
    with csv2.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    assert len(rows) == 53  # header + 52 phrases (includes 2 bystander/supporter phrases in 2.11)
    assert rows[0] == CSV_COLUMNS
    for r in rows[1:]:
        assert len(r) == len(CSV_COLUMNS)
    # Top 7 data rows MUST be 2.11 mental health (med-011-*)
    top7_ids = [r[0] for r in rows[1:8]]
    assert all(pid.startswith("med-011-") for pid in top7_ids), f"Expected 2.11 at top, got {top7_ids}"

    data = json.loads(json2.read_text(encoding="utf-8"))
    assert len(data["phrases"]) == 52
    for p in data["phrases"]:
        assert p["reviewed"] is False
        assert p["evalNotIndependent"] is False
        if p["sub"] == "suc-khoe-tinh-than":
            assert p["urgency"] == "high"
            assert p["routing"] == ["119", "1925"]
            assert p["regenerateWhenStrongModelAvailable"] is True
        if p["sub"] == "giay-kham-nhap-vien-thanh-toan":
            assert p["regenerateWhenStrongModelAvailable"] is True


def test_zh_anomaly_lint_and_opencc_jianchakan_fix() -> None:
    assert any(v.rule == "abnormal_char_duplication" for v in lint_zh_anomalies("請坐，我幫你檢檢視看。"))
    assert any(v.rule == "abnormal_clause_duplication" for v in lint_zh_anomalies("我吃完東西起全身上下起紅疹。"))
    assert any(v.rule == "foreign_char_in_zh" for v in lint_zh_anomalies("我的手腫起來วม了。"))
    # Valid compound overlaps & reduplications MUST pass
    assert lint_zh_anomalies("這裡發生機車車禍，自費費用比較高，我們談談看看。") == []
    # Root-cause OpenCC s2twp fix: 檢查看看 must NOT become 檢檢視看
    assert normalize_to_taiwan("請坐，我幫你檢查看看。") == "請坐，我幫你檢查看看。"


def test_shuibuzhaojiao_polyphone_override() -> None:
    from scripts.pinyin_gen import generate_pinyin
    from scripts.viread_gen import generate_viread

    py = generate_pinyin("我最近一直很焦慮而且睡不著覺。")
    vr, warns = generate_viread("我最近一直很焦慮而且睡不著覺。")
    assert "shuì bù zháo jiào" in py
    assert "shuầy pù tráo chiào" in vr
    assert any("đa âm - cần người xác nhận" in w and "著" in w and "覺" in w for w in warns)
