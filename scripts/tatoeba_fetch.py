"""Download Tatoeba text-only exports (cmn, vie, links) and pair vie-cmn sentences.

Strict rules:
- Text ONLY (never downloads audio).
- Domain allowlist: downloads.tatoeba.org only.
- Preserves sentence IDs, authors (username), and per-sentence license (CC0 1.0 vs CC BY 2.0 FR).
"""

from __future__ import annotations

import bz2
import json
import logging
import subprocess
import tarfile
import urllib.parse
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

RAW_DIR = Path("sources/tatoeba/raw")
PAIRED_OUT = Path("sources/tatoeba/paired_vie_cmn.jsonl")
STATS_OUT = Path("sources/tatoeba/fetch_stats.json")

ALLOWED_HOST = "downloads.tatoeba.org"

FILES = {
    "cmn_detailed": "https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences_detailed.tsv.bz2",
    "vie_detailed": "https://downloads.tatoeba.org/exports/per_language/vie/vie_sentences_detailed.tsv.bz2",
    "cmn_cc0": "https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences_CC0.tsv.bz2",
    "vie_cc0": "https://downloads.tatoeba.org/exports/per_language/vie/vie_sentences_CC0.tsv.bz2",
    "links": "https://downloads.tatoeba.org/exports/links.tar.bz2",
}


OPTIONAL_KEYS = {"cmn_cc0", "vie_cc0"}


def _download_file(url: str, dest: Path, force: bool = False, optional: bool = False) -> Path | None:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if host != ALLOWED_HOST:
        raise ValueError(f"Blocked download outside {ALLOWED_HOST}: {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("Using cached %s (%d bytes)", dest, dest.stat().st_size)
        return dest
    logger.info("Downloading %s -> %s", url, dest)
    proc = subprocess.run(
        ["curl.exe", "-fSL", "--retry", "3", "-o", str(dest), url],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        if optional:
            logger.warning("Optional file unavailable (%s); defaulting to CC BY 2.0 FR.", url)
            if dest.exists():
                dest.unlink()
            return None
        raise RuntimeError(f"Failed downloading {url}: {proc.stderr.strip()}")
    logger.info("Downloaded %s (%d bytes)", dest, dest.stat().st_size)
    return dest


def _load_cc0_ids(bz2_path: Path | None) -> set[int]:
    if bz2_path is None or not bz2_path.exists():
        return set()
    ids: set[int] = set()
    with bz2.open(bz2_path, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if parts and parts[0].isdigit():
                ids.add(int(parts[0]))
    return ids


def _load_detailed_sentences(bz2_path: Path, cc0_ids: set[int]) -> dict[int, dict]:
    sentences: dict[int, dict] = {}
    with bz2.open(bz2_path, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4 or not parts[0].isdigit():
                continue
            sid = int(parts[0])
            lang = parts[1]
            text = parts[2].strip()
            author = parts[3].strip()
            if not author or author == "\\N":
                author = "anonymous (Tatoeba)"
            sentences[sid] = {
                "id": sid,
                "lang": lang,
                "text": text,
                "author": author,
                "license": "CC0 1.0" if sid in cc0_ids else "CC BY 2.0 FR",
            }
    return sentences


def fetch_and_pair(force: bool = False) -> dict:
    paths: dict[str, Path | None] = {}
    for key, url in FILES.items():
        fname = Path(urllib.parse.urlparse(url).path).name
        paths[key] = _download_file(
            url, RAW_DIR / fname, force=force, optional=(key in OPTIONAL_KEYS)
        )

    logger.info("Loading CC0 ID sets...")
    cmn_cc0 = _load_cc0_ids(paths["cmn_cc0"])
    vie_cc0 = _load_cc0_ids(paths["vie_cc0"])

    logger.info("Loading cmn & vie detailed sentences...")
    assert paths["cmn_detailed"] is not None
    assert paths["vie_detailed"] is not None
    assert paths["links"] is not None
    cmn_sents = _load_detailed_sentences(paths["cmn_detailed"], cmn_cc0)
    vie_sents = _load_detailed_sentences(paths["vie_detailed"], vie_cc0)
    logger.info("Loaded %d cmn sentences, %d vie sentences", len(cmn_sents), len(vie_sents))

    logger.info("Streaming links.tar.bz2 to pair vie <-> cmn...")
    seen_pairs: set[tuple[int, int]] = set()
    with tarfile.open(paths["links"], "r:bz2") as tf:
        member = next((m for m in tf.getmembers() if m.name.endswith("links.csv")), None)
        if member is None:
            raise RuntimeError("links.csv not found inside links.tar.bz2")
        fobj = tf.extractfile(member)
        if fobj is None:
            raise RuntimeError("Could not extract links.csv")
        for raw_line in fobj:
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line or "\t" not in line:
                continue
            a_str, b_str = line.split("\t", 1)
            if not (a_str.isdigit() and b_str.isdigit()):
                continue
            a, b = int(a_str), int(b_str)
            if a in vie_sents and b in cmn_sents:
                seen_pairs.add((a, b))
            elif b in vie_sents and a in cmn_sents:
                seen_pairs.add((b, a))

    sorted_pairs = sorted(seen_pairs)
    PAIRED_OUT.parent.mkdir(parents=True, exist_ok=True)
    with PAIRED_OUT.open("w", encoding="utf-8") as out:
        for vie_id, cmn_id in sorted_pairs:
            v = vie_sents[vie_id]
            c = cmn_sents[cmn_id]
            record = {
                "vie_id": vie_id,
                "cmn_id": cmn_id,
                "vi_raw": v["text"],
                "zh_raw": c["text"],
                "vie_author": v["author"],
                "cmn_author": c["author"],
                "vie_license": v["license"],
                "cmn_license": c["license"],
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    stats = {
        "total_cmn_sentences": len(cmn_sents),
        "total_vie_sentences": len(vie_sents),
        "cmn_cc0_count": len(cmn_cc0),
        "vie_cc0_count": len(vie_cc0),
        "raw_vie_cmn_pairs": len(sorted_pairs),
        "unique_vie_ids_in_pairs": len({p[0] for p in sorted_pairs}),
        "unique_cmn_ids_in_pairs": len({p[1] for p in sorted_pairs}),
    }
    STATS_OUT.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Done! Raw vie-cmn pairs: %d", len(sorted_pairs))
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


if __name__ == "__main__":
    fetch_and_pair()
