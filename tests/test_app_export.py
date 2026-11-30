"""Tests for OpenCC s2twp protection exceptions, reply safety lint, and data/app/phrases.json schema."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.export_app_json import APP_OUT_PATH, check_app_block_reason
from scripts.taiwan_lint import (
    TaiwanLintError,
    lint_phrase_records,
    lint_reply_safety,
    normalize_to_taiwan,
)


@pytest.mark.parametrize(
    ("raw_text", "expected"),
    [
        ("請坐，我幫你檢查看看。", "請坐，我幫你檢查看看。"),
        ("請幫我查看一下。", "請幫我查看一下。"),
        ("在前面右轉的辦理窗口。", "在前面右轉的辦理窗口。"),
        ("我幫你查公車調度站電話。", "我幫你查公車調度站電話。"),
        ("我被限制自由不准出去！", "我被限制自由不准出去！"),
        ("我現在在臺北。", "我現在在台北。"),
    ],
)
def test_opencc_protect_exceptions(raw_text: str, expected: str) -> None:
    assert normalize_to_taiwan(raw_text) == expected


@pytest.mark.parametrize(
    ("reply_text", "expected_rule"),
    [
        ("我開一些止癢的藥給你用。", "reply_prescribe_medication"),
        ("Tôi kê cho bạn ít thuốc giảm ngứa.", "reply_prescribe_medication"),
        ("按時服藥就會好轉。", "reply_promise_prognosis"),
        ("Uống thuốc đúng giờ sẽ khỏi nhanh thôi.", "reply_promise_prognosis"),
        ("Uống thuốc sẽ khá hơn.", "reply_promise_prognosis"),
        ("1955一定會幫你解決問題。", "reply_promise_agency_outcome"),
        ("Đường dây 1955 chắc chắn giải quyết được.", "reply_promise_agency_outcome"),
    ],
)
def test_reply_safety_lint_blocks_prescriptions_and_promises(reply_text: str, expected_rule: str) -> None:
    errs = lint_reply_safety(reply_text, field="replies[0].zh", phrase_id="test-rep")
    assert any(e.rule == expected_rule and e.severity == "error" for e in errs)


def test_reply_safety_lint_allows_neutral_replies() -> None:
    assert lint_reply_safety("我幫你檢查一下。") == []
    assert lint_reply_safety("請先完成詳細檢查，再依檢查結果討論後續處理。") == []
    assert lint_reply_safety("我們一起聯絡1925尋求專業協助。") == []


def test_app_block_reason_rejects_placeholders_and_blocked_status() -> None:
    assert check_app_block_reason({"zh": "請聯絡＿＿＿！", "vi": "Gọi...", "slots": []}) is not None
    assert check_app_block_reason({"zh": "你好", "vi": "Chào", "zhAlternatives": ["請聯絡＿＿＿！"], "slots": []}) is not None
    assert check_app_block_reason({"zh": "你好", "vi": "Chào", "qualityFlag": "blocked", "slots": []}) == "status_blocked"
    assert check_app_block_reason({"zh": "我的{unknown}痛", "vi": "Đau {unknown}", "slots": []}) is not None


def test_app_phrases_json_schema_and_cleanliness() -> None:
    assert APP_OUT_PATH.exists(), "Run python -m scripts.export_app_json first"
    data = json.loads(APP_OUT_PATH.read_text(encoding="utf-8"))
    assert isinstance(data["phrases"], list)
    assert len(data["phrases"]) == 100  # 50 Đợt 1 + 52 Đợt 2 - 2 blocked (emg-008-001, emg-008-005 with ＿＿＿)

    for p in data["phrases"]:
        assert isinstance(p["replies"], list) and len(p["replies"]) >= 1
        assert isinstance(p["zhAlternatives"], list)
        assert isinstance(p["routing"], list)
        assert isinstance(p["slots"], list)
        assert isinstance(p["slotVariants"], list)
        assert isinstance(p["reviewed"], bool)
        assert p["urgency"] in ("emergency", "high", "normal")
        assert check_app_block_reason(p) is None, f"Blocked phrase leaked into app JSON: {p['id']}"

    # Must pass full Tier-1 lint with 0 errors
    lint_phrase_records(data["phrases"], fail_on_error=True)
