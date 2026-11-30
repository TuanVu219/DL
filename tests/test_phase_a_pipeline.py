"""Integration tests verifying Phase A outputs, schema, 2-tier lint, credits.json, and attribution."""

from __future__ import annotations

import json
import re
from pathlib import Path

from scripts.schema import PhraseDataset
from scripts.taiwan_lint import lint_phrase_records
from scripts.taxonomy import SUB_BY_PAIR


def test_phase_a_dataset_schema_and_lint() -> None:
    path = Path("data/tatoeba_phase_a.json")
    assert path.exists(), "data/tatoeba_phase_a.json must exist"
    raw = json.loads(path.read_text(encoding="utf-8"))
    dataset = PhraseDataset.model_validate(raw)

    assert "aspiration" in dataset.meta.legend
    assert "'" in dataset.meta.legend["aspiration"]
    assert len(dataset.phrases) > 0
    seen_ids: set[str] = set()
    for p in dataset.phrases:
        assert p.id not in seen_ids, f"Duplicate ID: {p.id}"
        seen_ids.add(p.id)
        assert (p.category, p.sub) in SUB_BY_PAIR, f"Invalid taxonomy: {p.category}/{p.sub}"
        assert p.source.type == "tatoeba"
        assert p.source.ref.startswith("tatoeba:vie=")
        assert p.source.author != ""
        assert p.source.license in ("CC BY 2.0 FR", "CC0 1.0")
        # All Khẩn cấp & Y tế Tatoeba phrases must be politely rewritten with derivedFrom
        if p.category in ("khan-cap", "kham-benh"):
            assert p.source.derivedFrom is not None, f"{p.id} missing derivedFrom"
            assert any(pol in p.zh for pol in ("請", "不好意思")), f"{p.id} not polite: {p.zh}"

    errors, _ = lint_phrase_records(raw["phrases"], fail_on_error=True)
    assert errors == []


def test_attribution_and_credits_json_cover_every_tatoeba_phrase() -> None:
    data = json.loads(Path("data/tatoeba_phase_a.json").read_text(encoding="utf-8"))
    attr = Path("ATTRIBUTION.md").read_text(encoding="utf-8")
    credits = json.loads(Path("data/credits.json").read_text(encoding="utf-8"))

    assert len(credits["tatoebaEntries"]) == len(data["phrases"])
    credit_ids = {e["phraseId"] for e in credits["tatoebaEntries"]}

    for p in data["phrases"]:
        assert p["id"] in credit_ids
        assert f"`{p['id']}`" in attr
        m = re.search(r"vie=(\d+),cmn=(\d+)", p["source"]["ref"])
        assert m is not None
        assert m.group(1) in attr
        assert m.group(2) in attr


def test_docs_sources_taiwan_vocab_and_pronunciation_exist() -> None:
    sources_md = Path("docs/sources.md").read_text(encoding="utf-8")
    assert "tatoeba.org/en/terms_of_use" in sources_md
    assert "KHÔNG nhúng" in sources_md
    assert "nhi.gov.tw" in sources_md
    assert "CẦN NGƯỜI XÁC MINH" in sources_md

    vocab_md = Path("docs/taiwan_vocab.md").read_text(encoding="utf-8")
    assert "Tầng CẢNH BÁO" in vocab_md
    assert "公積金" in vocab_md

    pron_md = Path("docs/pronunciation_rules.md").read_text(encoding="utf-8")
    assert "tóu fà" in pron_md
    assert "星期一" in pron_md
