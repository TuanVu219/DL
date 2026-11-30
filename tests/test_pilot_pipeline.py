"""Mocked end-to-end tests for Phase B Pilot 100 pipeline, evaluator, budget guard, and review CSV."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from scripts.export_review_csv import CSV_COLUMNS, export_review_batches, import_review_csv
from scripts.llm_client import LLMConfig, OpenAICompatibleClient, QuotaExhaustedError
from scripts.pilot_eval import audit_safety_and_disclaimers, evaluate_dataset_with_llm, prepare_phrase_for_eval
from scripts.pilot_generate import enrich_raw_llm_item, estimate_pilot_100_budget
from scripts.schema import PhraseDataset, PhraseDatasetMeta
from scripts.slot_render import build_slots_data


class _FakeLLMClient:
    def __init__(self, model: str = "gen-model", eval_model: str = "eval-model") -> None:
        self.config = LLMConfig(
            model=model,
            eval_model=eval_model,
            api_key="test-key",
            max_budget_usd=5.0,
        )

    def chat_json(self, system_prompt: str, user_prompt: str, model_override: str | None = None, temperature: float = 0.2):
        # Return independent scores: make second phrase score < 4.0 to test flagging
        return {
            "scores": [
                {
                    "id": "emg-001-001",
                    "taiwan_natural": 5,
                    "politeness_fit": 5,
                    "vi_match": 5,
                    "standalone_clarity": 5,
                    "reason": "",
                },
                {
                    "id": "med-003-001",
                    "taiwan_natural": 3,
                    "politeness_fit": 4,
                    "vi_match": 4,
                    "standalone_clarity": 4,
                    "reason": "Có thể nói tự nhiên hơn theo khẩu ngữ Đài",
                },
            ]
        }


def test_budget_estimate_and_cap_guard() -> None:
    est_ok = estimate_pilot_100_budget(LLMConfig(model="gemini-3.8-flash", eval_model="gemini-4-argon", max_budget_usd=5.0))
    assert est_ok["total_estimated_calls"] == 33
    assert est_ok["within_budget"] is True
    assert est_ok["distinct_eval_model"] is True
    assert est_ok["free_tier_assessment"]["generation_model_free_tier"] is True
    assert est_ok["free_tier_assessment"]["evaluation_model_free_tier"] is False

    est_over = estimate_pilot_100_budget(LLMConfig(model="gemini-3.8-flash", eval_model="gemini-4-argon", max_budget_usd=0.05))
    assert est_over["within_budget"] is False


def test_retry_on_429_and_reasoning_effort_low(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import httpx

    calls: list[dict] = []

    class _Resp:
        def __init__(self, status_code: int, body: dict, headers: dict | None = None) -> None:
            self.status_code = status_code
            self._body = body
            self.text = json.dumps(body)
            self.headers = headers or {}
            self.request = httpx.Request("POST", "https://example.invalid/chat/completions")

        def json(self) -> dict:
            return self._body

    responses = [
        _Resp(429, {"error": "rate_limited"}, headers={"Retry-After": "1"}),
        _Resp(
            200,
            {
                "choices": [{"message": {"content": '{"ok": true}'}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
            },
        ),
    ]

    class _FakeHttpxClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            calls.append({"url": url, "payload": json})
            return responses.pop(0)

    monkeypatch.setattr(httpx, "Client", _FakeHttpxClient)
    monkeypatch.setattr("scripts.llm_client.time.sleep", lambda _s: None)

    cfg = LLMConfig(
        model="gemini-3.7-flash",
        eval_model="gemini-4-hydrogen",
        api_key="dummy-not-printed",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        reasoning_effort="low",
        request_delay_sec=0.0,
        max_retries=2,
        cache_dir=tmp_path / "cache",
    )
    client = OpenAICompatibleClient(cfg)
    result = client.chat_json("sys", "usr")
    assert result == {"ok": True}
    assert len(calls) == 2
    assert calls[0]["payload"]["reasoning_effort"] == "low"
    assert client.budget.total_calls == 1

    # Second identical call MUST hit prompt-hash cache (0 additional HTTP calls!)
    result2 = client.chat_json("sys", "usr")
    assert result2 == {"ok": True}
    assert len(calls) == 2
    assert client.budget.cache_hits == 1

    # Persistent 429 raises QuotaExhaustedError so pipeline pauses & saves progress
    responses.extend([_Resp(429, {"error": "daily_quota"}) for _ in range(3)])
    with pytest.raises(QuotaExhaustedError):
        client.chat_json("sys", "different-prompt")


def test_enrich_eval_and_review_csv_roundtrip(tmp_path: Path) -> None:
    catalog = build_slots_data()["slots"]
    p1 = enrich_raw_llm_item(
        {
            "vi": "Xin giúp tôi gọi xe cứu thương 119!",
            "zh": "請幫我打119叫救護車！",
            "replies": [{"zh": "好，我馬上幫你打119。", "vi": "Được, tôi gọi 119 giúp bạn ngay."}],
            "tags": ["cấp cứu", "cap cuu", "119", "救護車"],
            "register": "urgent",
            "urgency": "emergency",
        },
        cat_slug="khan-cap",
        sub_slug="goi-119-110",
        seq=1,
        model_name="gen-model",
        slots_catalog=catalog,
    )
    p2 = enrich_raw_llm_item(
        {
            "vi": "Tôi bị đau {body_part} từ hôm qua.",
            "zh": "我從昨天開始{body_part}痛。",
            "replies": [{"zh": "有發燒嗎？", "vi": "Có sốt không?"}],
            "tags": ["đau", "dau", "痛"],
            "slots": ["body_part"],
            "register": "polite",
            "urgency": "normal",
        },
        cat_slug="kham-benh",
        sub_slug="trieu-chung-bo-phan",
        seq=1,
        model_name="gen-model",
        slots_catalog=catalog,
    )

    # Code generated all phonetics, number reading, slotVariants, and disclaimers
    assert "yāo yāo jiǔ" in p1.pinyin
    assert "iao iao chiểu" in p1.viRead
    assert p1.replies[0].pinyin != ""
    assert p2.disclaimer == "medical"
    assert len(p2.slotVariants) == len(catalog["body_part"])
    assert any("kāi shí shǒu" in (v.pinyinSpoken or "") for v in p2.slotVariants)

    # Requirement #3: prepare_phrase_for_eval renders a concrete slot value (no raw {body_part}!)
    eval_item_p2 = prepare_phrase_for_eval(p2, slots_catalog=catalog)
    assert "{body_part}" not in eval_item_p2["zh"]
    assert "{body_part}" not in eval_item_p2["vi"]
    assert eval_item_p2["zh"] == "我從昨天開始頭痛。"

    ds = PhraseDataset(
        meta=PhraseDatasetMeta(generatedAt="2026-11-30T00:00:00Z", phase="B-pilot-test"),
        phrases=[p1, p2],
    )
    assert audit_safety_and_disclaimers(ds.phrases) == []

    # Same eval model must raise
    with pytest.raises(RuntimeError):
        evaluate_dataset_with_llm(ds, _FakeLLMClient("same", "same"))  # type: ignore[arg-type]

    # Distinct eval model scores and flags p2 (< 4.0)
    summary = evaluate_dataset_with_llm(ds, _FakeLLMClient("gen-model", "eval-model"))  # type: ignore[arg-type]
    assert summary["evaluated_count"] == 2
    assert summary["flagged_ids"] == ["med-003-001"]
    assert "[FLAG eval=3.75]" in p2.reviewNotes

    # Export CSV & verify exact columns + round-trip import
    ds_file = tmp_path / "pilot_test.json"
    ds_file.write_text(json.dumps(ds.model_dump(by_alias=True), ensure_ascii=False, indent=2), encoding="utf-8")
    csvs = export_review_batches(ds_file, review_dir=tmp_path / "review", batch_size=100)
    assert len(csvs) == 1
    with csvs[0].open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == CSV_COLUMNS
        rows = list(reader)
    assert [r["id"] for r in rows] == ["emg-001-001", "med-003-001"]

    # Simulate Taiwanese reviewer approving p1 and editing p2
    rows[0]["tự nhiên(1-5)"] = "5"
    rows[1]["tự nhiên(1-5)"] = "4"
    rows[1]["cần sửa"] = "có"
    rows[1]["câu sửa"] = "不好意思，我從昨天開始{body_part}很痛。"
    with csvs[0].open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)

    res = import_review_csv(ds_file, csvs[0], reviewer_id="tw-01")
    assert res == {"reviewed_updated": 2, "zh_edited": 1}
    reloaded = json.loads(ds_file.read_text(encoding="utf-8"))
    assert reloaded["phrases"][0]["reviewed"] is True
    assert reloaded["phrases"][1]["zh"] == "不好意思，我從昨天開始{body_part}很痛。"
