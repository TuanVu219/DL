"""One-command runner for Phase B Pilot (Đợt 1: Khẩn cấp; Đợt 2: Y tế; or both).

Usage:
    python -m scripts.run_pilot_100 --dry-run
    python -m scripts.run_pilot_100 --category khan-cap --seed 42
    python -m scripts.run_pilot_100 --category kham-benh --seed 42
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from scripts.export_review_csv import export_review_batches
from scripts.llm_client import LLMConfig, OpenAICompatibleClient, QuotaExhaustedError
from scripts.pilot_eval import evaluate_dataset_with_llm
from scripts.pilot_generate import (
    ALLOWED_EMERGENCY_NUMBERS,
    estimate_pilot_100_budget,
    generate_pilot_100,
)
from scripts.pinyin_gen import detect_polyphone_watchlist

load_dotenv()

_NUM_RE = re.compile(r"\b(?:119|110|112|1955)\b")


def select_report_samples(phrases: list[dict], limit: int = 15) -> list[dict]:
    """Select sample phrases prioritizing: (1) lowest evalScore / flagged, (2) phone numbers,
    (3) {slot} phrases, (4) diverse subcategories.
    """
    selected: list[dict] = []
    seen: set[str] = set()

    def _add(p: dict) -> None:
        if len(selected) < limit and p["id"] not in seen:
            selected.append(p)
            seen.add(p["id"])

    # 1. Lowest evalScore / flagged first
    for p in sorted(
        phrases,
        key=lambda x: (
            x.get("evalScore") if x.get("evalScore") is not None else 9.9,
            0 if "[FLAG" in str(x.get("reviewNotes", "")) else 1,
            x["id"],
        ),
    ):
        if (p.get("evalScore") is not None and p["evalScore"] < 4.5) or "[FLAG" in str(p.get("reviewNotes", "")):
            _add(p)
        if len(selected) >= max(5, limit // 2):
            break

    # 2. Phrases containing phone numbers (119, 110, 112, 1955)
    phone_added = 0
    for p in phrases:
        if _NUM_RE.search(p["zh"]) or _NUM_RE.search(p["vi"]):
            before = len(selected)
            _add(p)
            if len(selected) > before:
                phone_added += 1
        if phone_added >= 4 or len(selected) >= limit:
            break

    # 3. Phrases containing {slot}
    slot_added = 0
    for p in phrases:
        if p.get("slots"):
            before = len(selected)
            _add(p)
            if len(selected) > before:
                slot_added += 1
        if slot_added >= 4 or len(selected) >= limit:
            break

    # 4. Fill remaining from remaining lowest-scored / diverse subs
    for p in sorted(
        phrases,
        key=lambda x: (x.get("evalScore") if x.get("evalScore") is not None else 9.9, x["id"]),
    ):
        _add(p)
        if len(selected) >= limit:
            break

    return selected


def summarize_score_distribution(phrases: list[dict]) -> dict:
    excluded = [p["id"] for p in phrases if p.get("evalNotIndependent")]
    scores = [
        float(p["evalScore"])
        for p in phrases
        if p.get("evalScore") is not None and not p.get("evalNotIndependent")
    ]
    if not scores:
        return {"count": 0, "excluded_not_independent_count": len(excluded)}
    bands = Counter()
    for s in scores:
        if s >= 4.75:
            bands["4.75-5.00"] += 1
        elif s >= 4.25:
            bands["4.25-4.74"] += 1
        elif s >= 4.00:
            bands["4.00-4.24"] += 1
        elif s >= 3.00:
            bands["3.00-3.99 (flagged)"] += 1
        else:
            bands["<3.00 (flagged)"] += 1
    return {
        "count": len(scores),
        "excluded_not_independent_count": len(excluded),
        "avg": round(sum(scores) / len(scores), 2),
        "min": min(scores),
        "max": max(scores),
        "bands": dict(bands),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase B Pilot (Khẩn cấp and/or Y tế).")
    parser.add_argument("--seed", type=int, default=int(os.getenv("PIPELINE_SEED", "42")))
    parser.add_argument(
        "--category",
        choices=("all", "khan-cap", "kham-benh", "giao-thong", "an-uong", "dot3", "cong-viec", "nha-o", "dot4", "sinh-vien", "cua-hang-tien-loi", "dot5"),
        default="all",
        help="Run Khẩn cấp, Y tế, Giao thông, Ăn uống, dot3, Công việc, Nhà ở, dot4, Sinh viên, Cửa hàng tiện lợi, dot5, or all.",
    )
    parser.add_argument("--model", type=str, default="", help="Override LLM_MODEL for generation.")
    parser.add_argument("--eval-model", type=str, default="", help="Override LLM_EVAL_MODEL for evaluation.")
    parser.add_argument("--dry-run", action="store_true", help="Print call/cost estimate only.")
    parser.add_argument("--approve-over-budget", action="store_true")
    parser.add_argument("--allow-same-eval-model", action="store_true")
    args = parser.parse_args()

    Path("logs").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(f"logs/pilot_{args.category}.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    config = LLMConfig()
    if args.model:
        config.model = args.model.strip()
    if args.eval_model:
        config.eval_model = args.eval_model.strip()
    estimate = estimate_pilot_100_budget(config)
    print("=== ƯỚC TÍNH CHI PHÍ THÍ ĐIỂM 100 CÂU (NHÓM 1 KHẨN CẤP + NHÓM 2 Y TẾ) ===")
    print(json.dumps(estimate, ensure_ascii=False, indent=2))

    if args.dry_run:
        return 0

    missing = []
    if not config.model:
        missing.append("LLM_MODEL")
    if not config.eval_model:
        missing.append("LLM_EVAL_MODEL")
    if not config.api_key:
        missing.append("LLM_API_KEY")
    if missing:
        print(f"STOP: Thiếu biến môi trường trong .env: {', '.join(missing)}. Chưa gọi API.")
        return 2

    if not estimate["within_budget"] and not args.approve_over_budget:
        print(
            f"STOP: Ước tính chi phí (${estimate['estimated_cost_usd_today']}) vượt trần "
            f"LLM_BUDGET_USD (${config.max_budget_usd}). Dừng chờ người dùng xác nhận!"
        )
        return 3

    client = OpenAICompatibleClient(config)
    if args.category == "all":
        cats: tuple[str, ...] = ("khan-cap", "kham-benh")
        out_json = Path("data/pilot_100.json")
    elif args.category == "dot3":
        cats = ("giao-thong", "an-uong")
        out_json = Path("data/pilot_dot3.json")
    elif args.category == "dot4":
        cats = ("cong-viec", "nha-o")
        out_json = Path("data/pilot_dot4.json")
    elif args.category == "dot5":
        cats = ("sinh-vien", "cua-hang-tien-loi")
        out_json = Path("data/pilot_dot5.json")
    else:
        cats = (args.category,)
        out_json = Path(f"data/pilot_{args.category.replace('-', '_')}.json")

    dataset, remaining_subs, rejected_log = generate_pilot_100(
        client, seed=args.seed, out_path=out_json, categories=cats
    )

    eval_paused = False
    eval_summary: dict = {}
    if not remaining_subs and dataset.phrases:
        try:
            eval_summary = evaluate_dataset_with_llm(
                dataset,
                client,
                allow_same_model=args.allow_same_eval_model,
            )
        except QuotaExhaustedError as exc:
            eval_paused = True
            eval_summary = {"paused_on_429": str(exc)}

    # Enforce reviewed=False on all Khẩn cấp & Y tế phrases (human review mandatory!)
    for p in dataset.phrases:
        p.reviewed = False
        p.reviewedBy = None
        p.reviewedAt = None

    out_json.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    start_batch = (
        5
        if args.category in ("dot5", "sinh-vien", "cua-hang-tien-loi")
        else 4
        if args.category in ("dot4", "cong-viec", "nha-o")
        else 3
        if args.category in ("dot3", "giao-thong", "an-uong")
        else 2 if args.category == "kham-benh" else 1
    )
    csv_files = export_review_batches(out_json, review_dir=Path("review"), batch_size=100, start_batch_num=start_batch)

    phrase_dicts = [p.model_dump(by_alias=True) for p in dataset.phrases]
    polyphone_counts: Counter[str] = Counter()
    for p in phrase_dicts:
        for ch in detect_polyphone_watchlist(p["zh"]):
            polyphone_counts[ch] += 1

    rejected_by_reason = Counter(r["reason"] for r in rejected_log)
    sample_n = 15 if args.category != "all" else 30

    report = {
        "category": args.category,
        "output_json": out_json.as_posix(),
        "review_csv_files": [p.as_posix() for p in csv_files],
        "paused_remaining_subcats": remaining_subs,
        "eval_paused_on_429": eval_paused,
        "actual_calls": client.budget.total_calls,
        "cache_hits": client.budget.cache_hits,
        "actual_input_tokens": client.budget.total_input_tokens,
        "actual_output_tokens": client.budget.total_output_tokens,
        "per_model_usage": client.budget.per_model_usage,
        "total_phrases_kept": len(phrase_dicts),
        "total_rejected": len(rejected_log),
        "rejected_by_reason": dict(rejected_by_reason),
        "rejected_log": rejected_log,
        "score_distribution": summarize_score_distribution(phrase_dicts),
        "eval_summary": eval_summary,
        "polyphones_encountered": dict(polyphone_counts.most_common()),
        "phrases_with_polyphones": sum(
            1 for p in phrase_dicts if any("đa âm - cần người xác nhận" in w for w in (p.get("viReadWarn") or []))
        ),
        "phrases_with_phone_numbers": sum(
            1 for p in phrase_dicts if _NUM_RE.search(p["zh"]) or _NUM_RE.search(p["vi"])
        ),
        "phrases_with_slots": sum(1 for p in phrase_dicts if p.get("slots")),
        "samples": select_report_samples(phrase_dicts, limit=sample_n),
    }
    report_path = Path(f"sources/pilot_{args.category.replace('-', '_')}_report.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("samples", "rejected_log")}, ensure_ascii=False, indent=2))
    if remaining_subs or eval_paused:
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
