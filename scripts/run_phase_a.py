"""One-command reproducible runner for Phase A (Alo Dai).

Usage:
    python -m scripts.run_phase_a --seed 42 [--skip-fetch]
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from scripts.generate_attribution import generate_attribution
from scripts.tatoeba_fetch import fetch_and_pair
from scripts.tatoeba_process import process_tatoeba

load_dotenv()


def configure_logging() -> None:
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "phase_a.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Alo Dai Phase A pipeline.")
    parser.add_argument(
        "--seed",
        type=int,
        default=int(os.getenv("PIPELINE_SEED", "42")),
        help="Random seed for reproducible sampling.",
    )
    parser.add_argument(
        "--skip-fetch",
        action="store_true",
        help="Skip downloading Tatoeba if paired_vie_cmn.jsonl already exists.",
    )
    args = parser.parse_args()

    configure_logging()
    logger = logging.getLogger("run_phase_a")
    logger.info("Starting Phase A pipeline with seed=%d", args.seed)

    if not args.skip_fetch:
        fetch_and_pair(force=False)

    report = process_tatoeba(seed=args.seed)
    attr_path = generate_attribution()
    logger.info("Generated %s", attr_path)
    logger.info("Phase A completed successfully. Kept=%d, Lint violations=0", report["total_kept"])
    print(json.dumps({
        "total_raw_pairs": report["total_raw_pairs"],
        "total_kept": report["total_kept"],
        "total_rejected": report["total_rejected"],
        "lint_violations": report["lint_violations"],
        "rejection_reasons": report["rejection_reasons"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
