"""Integration tests verifying Phase A outputs, schema, lint, and attribution."""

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

    # Mandatory Taiwan lint gate
    violations = lint_phrase_records(raw["phrases"], fail_on_error=True)
    assert violations == []


def test_attribution_covers_every_tatoeba_phrase() -> None:
    data = json.loads(Path("data/tatoeba_phase_a.json").read_text(encoding="utf-8"))
    attr = Path("ATTRIBUTION.md").read_text(encoding="utf-8")
    for p in data["phrases"]:
        assert f"`{p['id']}`" in attr, f"Missing phrase {p['id']} in ATTRIBUTION.md"
        m = re.search(r"vie=(\d+),cmn=(\d+)", p["source"]["ref"])
        assert m is not None
        assert m.group(1) in attr
        assert m.group(2) in attr


def test_docs_sources_and_taiwan_vocab_exist() -> None:
    sources_md = Path("docs/sources.md").read_text(encoding="utf-8")
    assert "tatoeba.org/en/terms_of_use" in sources_md
    assert "CC BY 2.0 FR" in sources_md
    assert "nhi.gov.tw" in sources_md
    assert "403" in sources_md

    vocab_md = Path("docs/taiwan_vocab.md").read_text(encoding="utf-8")
    assert "計程車" in vocab_md
    assert "行動電源" in vocab_md
