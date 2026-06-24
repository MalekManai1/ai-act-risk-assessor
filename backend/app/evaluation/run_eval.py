"""Evaluation harness for the AI Act Compliance Analyzer gold set.

Usage:
    python -m app.evaluation.run_eval --mode retrieval --retriever dense --k 5
    python -m app.evaluation.run_eval --mode retrieval --retriever bm25 --k 5
    python -m app.evaluation.run_eval --mode retrieval --retriever hybrid --k 5
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.metrics import (
    compute_hit_rate,
    compute_hit_rate_by_tier,
    compute_latency_stats,
    expected_articles_match,
    normalize_article_label,
    parse_expected_articles,
)
from app.kb.ingest_ai_act import VECTORSTORE_DIR
from app.kb.retriever import RETRIEVER_CHOICES, retrieve_ai_act_context_by_method

EVAL_DIR = Path(__file__).parent
GOLD_SET_PATH = EVAL_DIR / "gold_set.csv"
RESULTS_DIR = Path(__file__).parent.parent.parent / "data" / "processed"

REQUIRED_COLUMNS: tuple[str, ...] = (
    "case_id",
    "system_name",
    "description",
    "expected_risk_tier",
    "expected_articles",
    "expected_domain",
    "source_type",
    "source_reference",
    "notes",
)

VECTORSTORE_NOT_FOUND_MESSAGE = (
    "Vectorstore not found. Run python -m app.kb.ingest_ai_act first."
)


def _vectorstore_is_ready(vectorstore_dir: Path = VECTORSTORE_DIR) -> bool:
    if not vectorstore_dir.is_dir():
        return False
    return any(vectorstore_dir.iterdir())


def _results_path_for_retriever(retriever: str) -> Path:
    if retriever == "dense":
        return RESULTS_DIR / "retrieval_eval_results.json"
    return RESULTS_DIR / f"retrieval_eval_results_{retriever}.json"


def load_gold_set(path: Path = GOLD_SET_PATH) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Gold set not found: {path}")

    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"Gold set CSV has no header row: {path}")

        missing_columns = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing_columns:
            missing_list = ", ".join(missing_columns)
            raise ValueError(f"Gold set missing required columns: {missing_list}")

        rows = [dict(row) for row in reader]

    if not rows:
        raise ValueError(f"Gold set is empty: {path}")

    return rows


def _extract_retrieved_articles(results: list[dict[str, Any]], limit: int) -> list[str]:
    articles: list[str] = []
    for item in results[:limit]:
        article = normalize_article_label(str(item.get("article", "")))
        if article and article not in articles:
            articles.append(article)
    return articles


def evaluate_retrieval_case(
    case: dict[str, str],
    *,
    k: int,
    retriever: str,
    retrieve_fn: Callable[[str, int], list[dict[str, Any]]],
) -> dict[str, Any]:
    description = case["description"].strip()
    expected_articles = case.get("expected_articles", "").strip()
    expected_labels = parse_expected_articles(expected_articles)

    if not expected_labels:
        return {
            "case_id": case["case_id"],
            "system_name": case["system_name"],
            "expected_risk_tier": case["expected_risk_tier"],
            "expected_articles": expected_articles,
            "retrieved_articles": [],
            "retrieved_articles_top3": [],
            "retrieved_articles_top5": [],
            "hit_at_3": False,
            "hit_at_5": False,
            "hit": False,
            "top_result_article": None,
            "top_result_score": None,
            "latency_ms": None,
            "skipped": True,
            "assessment_focus": case.get("assessment_focus", ""),
            "notes": case.get("notes", ""),
        }

    retrieval_k = max(k, 5, 3)
    started = time.perf_counter()
    retrieved = retrieve_fn(description, retrieval_k)
    latency_ms = (time.perf_counter() - started) * 1000

    retrieved_top3 = _extract_retrieved_articles(retrieved, 3)
    retrieved_top5 = _extract_retrieved_articles(retrieved, 5)
    retrieved_articles = _extract_retrieved_articles(retrieved, retrieval_k)

    top_result = retrieved[0] if retrieved else {}
    top_article = normalize_article_label(str(top_result.get("article", ""))) or None
    top_score = top_result.get("score")
    if top_score is None:
        top_score = top_result.get("rrf_score")

    return {
        "case_id": case["case_id"],
        "system_name": case["system_name"],
        "expected_risk_tier": case["expected_risk_tier"],
        "expected_articles": expected_articles,
        "expected_articles_parsed": expected_labels,
        "retrieved_articles": retrieved_articles,
        "retrieved_articles_top3": retrieved_top3,
        "retrieved_articles_top5": retrieved_top5,
        "hit_at_3": expected_articles_match(expected_articles, retrieved_top3),
        "hit_at_5": expected_articles_match(expected_articles, retrieved_top5),
        "hit": expected_articles_match(expected_articles, retrieved_articles[:k]),
        "top_result_article": top_article,
        "top_result_score": top_score,
        "latency_ms": latency_ms,
        "skipped": False,
        "assessment_focus": case.get("assessment_focus", ""),
        "notes": case.get("notes", ""),
    }


def run_retrieval_evaluation(
    *,
    k: int = 5,
    retriever: str = "dense",
    gold_set_path: Path = GOLD_SET_PATH,
    vectorstore_dir: Path = VECTORSTORE_DIR,
    results_path: Path | None = None,
) -> dict[str, Any]:
    normalized_retriever = retriever.strip().lower()
    if normalized_retriever not in RETRIEVER_CHOICES:
        choices = ", ".join(RETRIEVER_CHOICES)
        raise ValueError(f"Unknown retriever '{retriever}'. Choose one of: {choices}")

    if normalized_retriever in {"dense", "hybrid"} and not _vectorstore_is_ready(vectorstore_dir):
        raise FileNotFoundError(VECTORSTORE_NOT_FOUND_MESSAGE)

    output_path = results_path or _results_path_for_retriever(normalized_retriever)

    def retrieve_fn(description: str, retrieval_k: int) -> list[dict[str, Any]]:
        return retrieve_ai_act_context_by_method(
            description,
            k=retrieval_k,
            retriever=normalized_retriever,
            vectorstore_dir=vectorstore_dir,
        )

    cases = load_gold_set(gold_set_path)
    case_results = [
        evaluate_retrieval_case(
            case,
            k=k,
            retriever=normalized_retriever,
            retrieve_fn=retrieve_fn,
        )
        for case in cases
    ]

    evaluable_results = [result for result in case_results if not result["skipped"]]
    skipped_results = [result for result in case_results if result["skipped"]]
    misses = [
        result
        for result in evaluable_results
        if not result["hit_at_5"]
    ]
    latency_seconds = [
        result["latency_ms"] / 1000
        for result in evaluable_results
        if result.get("latency_ms") is not None
    ]

    summary = {
        "mode": "retrieval",
        "retriever": normalized_retriever,
        "evaluated_at": datetime.now(UTC).isoformat(),
        "k": k,
        "total_cases": len(case_results),
        "evaluated_cases": len(evaluable_results),
        "skipped_no_article_cases": len(skipped_results),
        "hit_rate_at_3": compute_hit_rate(case_results, k=3),
        "hit_rate_at_5": compute_hit_rate(case_results, k=5),
        "hit_rate_by_tier": compute_hit_rate_by_tier(case_results),
        "latency": compute_latency_stats(latency_seconds),
        "misses": [
            {
                "case_id": result["case_id"],
                "expected_articles": result["expected_articles"],
                "retrieved_articles_top5": result["retrieved_articles_top5"],
                "top_result_article": result["top_result_article"],
            }
            for result in misses
        ],
        "results": case_results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    summary["results_path"] = str(output_path)

    return summary


def _format_miss_line(miss: dict[str, Any]) -> str:
    retrieved = ", ".join(miss.get("retrieved_articles_top5", [])) or "none"
    return (
        f"- {miss['case_id']} expected {miss['expected_articles']} "
        f"but retrieved {retrieved}"
    )


def print_retrieval_report(summary: dict[str, Any]) -> None:
    print("Retrieval Evaluation")
    print(f"Retriever: {summary['retriever']}")
    print(f"Total cases: {summary['total_cases']}")
    print(f"Evaluated cases: {summary['evaluated_cases']}")
    print(f"Skipped no-article cases: {summary['skipped_no_article_cases']}")
    print(f"Hit-rate@3: {summary['hit_rate_at_3']:.1%}")
    print(f"Hit-rate@5: {summary['hit_rate_at_5']:.1%}")
    print()
    print("Per-tier hit-rate@5:")
    for tier, rate in summary["hit_rate_by_tier"].items():
        print(f"- {tier}: {rate:.1%}")
    print()
    latency = summary.get("latency", {})
    if latency:
        print(
            "Latency (evaluated cases): "
            f"mean {latency.get('mean_ms', 0.0):.1f} ms, "
            f"median {latency.get('median_ms', 0.0):.1f} ms, "
            f"total {latency.get('total_ms', 0.0):.1f} ms"
        )
        print()
    print(
        "minimal-risk/no expected article: "
        f"skipped ({summary['skipped_no_article_cases']} cases)"
    )
    print()
    print("Misses:")
    if summary["misses"]:
        for miss in summary["misses"]:
            print(_format_miss_line(miss))
    else:
        print("- none")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run AI Act Compliance Analyzer evaluation")
    parser.add_argument(
        "--mode",
        choices=["retrieval"],
        default="retrieval",
        help="Evaluation mode (currently retrieval only)",
    )
    parser.add_argument(
        "--retriever",
        choices=list(RETRIEVER_CHOICES),
        default="dense",
        help="Retrieval method to evaluate (default: dense)",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=5,
        help="Top-k retrieval depth used for per-case hit evaluation",
    )
    args = parser.parse_args(argv)

    if args.k < 1:
        print("ERROR: --k must be at least 1", file=sys.stderr)
        return 1

    try:
        if args.mode == "retrieval":
            summary = run_retrieval_evaluation(k=args.k, retriever=args.retriever)
            print_retrieval_report(summary)
            print()
            print(f"Detailed results saved to: {summary['results_path']}")
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ImportError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
