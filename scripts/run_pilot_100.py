"""One-command runner for Phase B Pilot (100 phrases: 50 Khẩn cấp + 50 Y tế).

Usage:
    python -m scripts.run_pilot_100 --dry-run
    python -m scripts.run_pilot_100 --seed 42
"""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from scripts.export_review_csv import export_review_batches
from scripts.llm_client import LLMConfig, OpenAICompatibleClient
from scripts.pilot_eval import evaluate_dataset_with_llm
from scripts.pilot_generate import estimate_pilot_100_budget, generate_pilot_100

load_dotenv()


def select_30_report_samples(phrases: list[dict]) -> list[dict]:
    """Select 30 samples prioritizing lowest evalScore and emergency phrases."""
    sorted_low = sorted(
        phrases,
        key=lambda p: (
            p.get("evalScore") if p.get("evalScore") is not None else 9.9,
            0 if p.get("category") == "khan-cap" else 1,
            p.get("id", ""),
        ),
    )
    selected: list[dict] = []
    seen: set[str] = set()
    # First take up to 15 lowest-scored / flagged items
    for p in sorted_low:
        if len(selected) >= 15:
            break
        selected.append(p)
        seen.add(p["id"])
    # Next prioritize remaining Khẩn cấp up to 22 total
    for p in phrases:
        if len(selected) >= 22:
            break
        if p["category"] == "khan-cap" and p["id"] not in seen:
            selected.append(p)
            seen.add(p["id"])
    # Fill remaining to 30 from Y tế (preferring slot phrases & diverse subs)
    for p in phrases:
        if len(selected) >= 30:
            break
        if p["id"] not in seen:
            selected.append(p)
            seen.add(p["id"])
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase B Pilot (100 phrases: Khẩn cấp + Y tế).")
    parser.add_argument("--seed", type=int, default=int(os.getenv("PIPELINE_SEED", "42")))
    parser.add_argument(
        "--category",
        choices=("all", "khan-cap", "kham-benh"),
        default="all",
        help="Run Khẩn cấp first (8 subcats), then Y tế (11 subcats), or both.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print call/cost estimate only.")
    parser.add_argument("--approve-over-budget", action="store_true")
    parser.add_argument("--allow-same-eval-model", action="store_true")
    args = parser.parse_args()

    Path("logs").mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler("logs/pilot_100.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    config = LLMConfig()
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
    cats = ("khan-cap", "kham-benh") if args.category == "all" else (args.category,)
    out_json = Path("data/pilot_100.json")
    dataset, remaining_subs = generate_pilot_100(client, seed=args.seed, out_path=out_json, categories=cats)
    if remaining_subs:
        print(f"PAUSED (429 daily quota): saved {len(dataset.phrases)} phrases. Remaining subcats: {remaining_subs}")
        print("Chạy lại đúng lệnh này vào ngày mai — cache theo hash prompt sẽ tự bỏ qua các nhóm đã sinh.")
        return 4

    eval_summary = evaluate_dataset_with_llm(
        dataset,
        client,
        allow_same_model=args.allow_same_eval_model,
    )
    out_json.write_text(
        json.dumps(dataset.model_dump(by_alias=True), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    csv_files = export_review_batches(out_json, review_dir=Path("review"), batch_size=100)

    phrase_dicts = [p.model_dump(by_alias=True) for p in dataset.phrases]
    report = {
        "estimate": estimate,
        "actual_calls": client.budget.total_calls,
        "actual_input_tokens": client.budget.total_input_tokens,
        "actual_output_tokens": client.budget.total_output_tokens,
        "actual_spent_usd": round(client.budget.spent_usd, 4),
        "total_phrases": len(phrase_dicts),
        "eval_summary": eval_summary,
        "review_csv_files": [p.as_posix() for p in csv_files],
        "sample_30": select_30_report_samples(phrase_dicts),
    }
    Path("sources/pilot_100_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "sample_30"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
