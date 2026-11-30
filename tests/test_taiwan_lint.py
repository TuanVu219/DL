"""Unit tests for Taiwan Traditional Chinese normalizer & mandatory linter."""

from __future__ import annotations

import pytest

from scripts.taiwan_lint import (
    TaiwanLintError,
    lint_phrase_records,
    lint_taiwan_text,
    normalize_to_taiwan,
)


@pytest.mark.parametrize(
    "valid_tw",
    [
        "不好意思，請問捷運站怎麼走？",
        "我要用悠遊卡儲值五百元。",
        "我從昨天開始{body_part}痛。",
        "請問這裡可以刷金融卡嗎？",
        "我的居留證和身分證不見了，我要報警。",
        "請問可以幫我列印這份文件嗎？",
        "房東，房間的冷氣壞了，麻煩找人來看一下。",
        "老闆，這碗牛肉麵不要辣，謝謝。",
        "我需要統一發票，存載具就好。",
        "請問高鐵和台鐵的月台在哪裡？",
        "請幫我打119，這裡有人受傷了！",
        "我想領錢，可是提款機把我的提款卡吃掉了。",
        "請問這附近有便利商店或診所嗎？",
    ],
)
def test_valid_taiwan_sentences_pass(valid_tw: str) -> None:
    assert lint_taiwan_text(valid_tw) == []


@pytest.mark.parametrize(
    "bad_text,expected_rule",
    [
        ("请问地铁站在哪里？", "simplified_char"),
        ("我想坐出租車去機場。", "mainland_vocab"),
        ("請幫我叫外賣。", "mainland_vocab"),
        ("房間的空調壞了。", "mainland_vocab"),
        ("我的身份證不見了。", "mainland_vocab"),
        ("我忘了帶充電寶。", "mainland_vocab"),
        ("服務員，我要買單。", "mainland_vocab"),
        ("我想去公安局報警。", "mainland_vocab"),
        ("這個月的工資還沒發。", "mainland_vocab"),
        ("這兒離地鐵很近。", "mainland_vocab"),
        ("我沒有收到短信。", "mainland_vocab"),
        ("请问医院里面怎么走？", "simplified_compound"),
    ],
)
def test_violations_are_caught(bad_text: str, expected_rule: str) -> None:
    violations = lint_taiwan_text(bad_text)
    assert len(violations) > 0
    assert any(v.rule == expected_rule for v in violations)


@pytest.mark.parametrize(
    "src,expected_substr",
    [
        ("我想打车去地铁站", "捷運"),
        ("请帮我打印文件", "列印"),
        ("我的身份证和医保卡丢了", "身分證"),
        ("我的身份证和医保卡丢了", "健保卡"),
        ("房东，空调坏了", "冷氣"),
        ("我从昨天开始{body_part}痛", "{body_part}"),
        ("我买了方便面和酸奶", "泡麵"),
        ("我买了方便面和酸奶", "優格"),
        ("请给我一个塑料袋", "塑膠袋"),
        ("我要去取款机取钱", "提款機"),
        ("我要去取款机取钱", "領錢"),
    ],
)
def test_normalize_to_taiwan_produces_lint_clean_output(src: str, expected_substr: str) -> None:
    out = normalize_to_taiwan(src)
    assert expected_substr in out
    assert lint_taiwan_text(out) == []


def test_lint_phrase_records_fails_hard_on_violation() -> None:
    bad_records = [
        {
            "id": "trn-001-001",
            "zh": "請問地鐵站在哪裡？",
            "replies": [],
        }
    ]
    with pytest.raises(TaiwanLintError):
        lint_phrase_records(bad_records, fail_on_error=True)


def test_lint_phrase_records_checks_replies_too() -> None:
    bad_reply_records = [
        {
            "id": "trn-001-002",
            "zh": "請問捷運站在哪裡？",
            "replies": [{"zh": "往前走就到地鐵了。", "pinyin": "...", "vi": "..."}],
        }
    ]
    with pytest.raises(TaiwanLintError):
        lint_phrase_records(bad_reply_records, fail_on_error=True)
