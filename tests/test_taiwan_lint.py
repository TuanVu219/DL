"""Unit tests for two-tier Taiwan Traditional Chinese normalizer & mandatory linter."""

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
def test_tier1_forbidden_caught_as_error(bad_text: str, expected_rule: str) -> None:
    violations = lint_taiwan_text(bad_text)
    errors = [v for v in violations if v.severity == "error"]
    assert len(errors) > 0
    assert any(v.rule == expected_rule for v in errors)


@pytest.mark.parametrize(
    "warn_text,term",
    [
        ("請問公積金怎麼算？", "公積金"),
        ("這份工作有五險一金嗎？", "五險一金"),
        ("我想搭動車去南部。", "動車"),
        ("司機師傅，請問到火車站嗎？", "司機師傅"),
        ("早上好，請問今天有開門嗎？", "早上好"),
        ("大夫，我喉嚨很痛。", "大夫"),
        ("請問住院部在哪一樓？", "住院部"),
        ("請問保安宮怎麼走？", "保安"),
        ("我喜歡吃米飯。", "米飯"),
    ],
)
def test_tier2_warning_never_auto_replaced_and_does_not_fail(warn_text: str, term: str) -> None:
    # normalize_to_taiwan must NOT blindly overwrite Tier-2 warning terms
    normalized = normalize_to_taiwan(warn_text)
    assert term in normalized

    # lint_phrase_records must NOT raise on Tier-2 warnings
    errors, warnings = lint_phrase_records(
        [{"id": "soc-001-001", "zh": normalized, "replies": []}],
        fail_on_error=True,
    )
    assert errors == []
    assert any(w.found == term and w.severity == "warning" for w in warnings)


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
    assert [v for v in lint_taiwan_text(out) if v.severity == "error"] == []


def test_lint_phrase_records_fails_hard_on_tier1_violation() -> None:
    bad_records = [{"id": "trn-001-001", "zh": "請問地鐵站在哪裡？", "replies": []}]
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


def test_lint_zh_blocks_stray_latin_allows_whitelist() -> None:
    from scripts.taiwan_lint import lint_zh_anomalies

    # Blocked stray Latin inside Hanzi
    assert any(v.rule == "stray_latin_in_zh" for v in lint_zh_anomalies("不好意思，我把東西g落車上了。"))
    assert any(v.rule == "stray_latin_in_zh" for v in lint_zh_anomalies("這道菜is招牌菜。"))

    # Allowed whitelist tokens + {slot}
    assert lint_zh_anomalies("請問YouBike站在哪裡？") == []
    assert lint_zh_anomalies("請問附近有ATM或7-11嗎？") == []
    assert lint_zh_anomalies("請問去{place}要搭MRT嗎？") == []
    assert lint_zh_anomalies("請問可以照X光嗎？") == []
    assert lint_zh_anomalies("請問可以用USB列印A4的PDF檔案嗎？") == []
    assert any(v.rule == "mainland_vocab" for v in lint_taiwan_text("請問可以幫我複印這張紙嗎？"))
    assert any(v.rule == "mainland_vocab" for v in lint_taiwan_text("請問可以寄快遞嗎？"))


def test_lint_zh_blocks_stray_spaces_and_slot_spaces() -> None:
    from scripts.taiwan_lint import lint_zh_anomalies

    assert any(v.rule == "stray_space_between_cjk" for v in lint_zh_anomalies("請問入境 登記表在哪裡填寫？"))
    assert any(v.rule == "stray_space_between_cjk" for v in lint_zh_anomalies("請直 走到底。"))
    assert any(v.rule == "stray_space_around_slot" for v in lint_zh_anomalies("請問這道 {food} 有豬肉嗎？"))
    assert lint_zh_anomalies("請問這道{food}有豬肉嗎？") == []


def test_lint_zh_blocks_repeated_punctuation_allows_ellipsis() -> None:
    from scripts.taiwan_lint import lint_zh_anomalies

    assert any(v.rule == "repeated_punctuation" for v in lint_zh_anomalies("好的,,馬上送到。"))
    assert any(v.rule == "repeated_punctuation" for v in lint_zh_anomalies("好的，,放門口了。"))
    assert any(v.rule == "repeated_punctuation" for v in lint_zh_anomalies("請問在哪裡？？"))
    assert any(v.rule == "repeated_punctuation" for v in lint_zh_anomalies("謝謝。。"))
    # Standard ellipsis must be allowed
    assert lint_zh_anomalies("請問……這是什麼？") == []
    assert lint_zh_anomalies("請問...這是什麼？") == []


def test_lint_food_menu_term_and_opencc_protects_caidan() -> None:
    from scripts.taiwan_lint import lint_zh_anomalies

    # 選單 forbidden in an-uong, allowed in non-food UI context
    assert any(
        v.rule == "food_menu_term"
        for v in lint_zh_anomalies("不好意思，可以給我選單嗎？", category="an-uong")
    )
    assert lint_zh_anomalies("不好意思，可以給我菜單嗎？", category="an-uong") == []
    # OpenCC s2twp must NOT turn 菜單/菜单 into 選單, or 社區/社区 into 社群
    assert normalize_to_taiwan("請給我菜單。") == "請給我菜單。"
    assert normalize_to_taiwan("请给我菜单。") == "請給我菜單。"
    assert normalize_to_taiwan("請問社區對於搬家貨車停靠有什麼規定嗎？") == "請問社區對於搬家貨車停靠有什麼規定嗎？"
    assert normalize_to_taiwan("请问社区有统一收垃圾的地方吗？") == "請問社區有統一收垃圾的地方嗎？"
    assert normalize_to_taiwan("我有列印代碼，請問怎麼操作？") == "我有列印代碼，請問怎麼操作？"
    assert normalize_to_taiwan("我有列印代码，请问怎么操作？") == "我有列印代碼，請問怎麼操作？"


def test_lint_safety_cong_viec_and_nha_o() -> None:
    from scripts.taiwan_lint import lint_safety

    # cong-viec: block threats, absconding (逃跑/落跑/偷跑), law/fine citations, 1955 outcome promises
    assert any(v.rule == "labor_threat_or_violence" for v in lint_safety("我要告死你，讓你倒閉！", category="cong-viec"))
    assert any(v.rule == "labor_advise_abscond" for v in lint_safety("受不了就落跑吧。", category="cong-viec"))
    assert any(v.rule == "labor_advise_abscond" for v in lint_safety("不要偷偷離開工廠逃跑。", category="cong-viec"))
    assert any(v.rule == "labor_cite_law_or_fine" for v in lint_safety("根據勞基法第24條，雇主會被罰款2萬元。", category="cong-viec"))
    assert any(v.rule == "labor_promise_outcome" for v in lint_safety("打1955一定會幫你拿回薪水。", category="cong-viec"))
    assert any(v.rule == "labor_promise_outcome" for v in lint_safety("Gọi 1955 chắc chắn đòi được tiền.", category="cong-viec"))
    # Polite factual/dispute/1955 routing questions are allowed
    assert lint_safety("不好意思，請問這張薪資單上的扣款項目是什麼？", category="cong-viec") == []
    assert lint_safety("我想打1955專線詢問勞動權益。", category="cong-viec") == []

    # nha-o: block legal guarantees on deposit/lease/eviction
    assert any(v.rule == "housing_legal_guarantee" for v in lint_safety("房東依法必須退還押金，你一定可以拿回押金。", category="nha-o"))
    assert any(v.rule == "housing_legal_guarantee" for v in lint_safety("Bạn chắc chắn lấy lại được tiền cọc.", category="nha-o"))
    # Everyday housing questions are allowed
    assert lint_safety("不好意思，請問退租的時候押金怎麼退還？", category="nha-o") == []
    assert lint_safety("房東您好，房間的{appliance}壞掉了，可以請人來修嗎？", category="nha-o") == []
