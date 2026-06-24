"""Tests for gold set and retrieval evaluation metrics."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.evaluation.metrics import (
    compute_hit_rate,
    compute_hit_rate_by_tier,
    compute_latency_stats,
    expected_articles_match,
    normalize_article_label,
    parse_expected_articles,
)
from app.evaluation.run_eval import (
    GOLD_SET_PATH,
    REQUIRED_COLUMNS,
    VECTORSTORE_NOT_FOUND_MESSAGE,
    evaluate_retrieval_case,
    load_gold_set,
    main as run_eval_main,
    run_retrieval_evaluation,
)
from app.kb.ingest_ai_act import ingest_ai_act_index

REQUIRED_RISK_TIERS = {
    "high-risk",
    "limited-risk",
    "minimal-risk",
    "prohibited",
    "gpai",
}


def test_gold_set_csv_exists() -> None:
    assert GOLD_SET_PATH.is_file()


def test_gold_set_has_at_least_25_cases() -> None:
    cases = load_gold_set()
    assert len(cases) >= 25


def test_gold_set_has_required_columns() -> None:
    with GOLD_SET_PATH.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        for column in REQUIRED_COLUMNS:
            assert column in reader.fieldnames


def test_gold_set_has_source_type_column() -> None:
    cases = load_gold_set()
    assert all(case["source_type"] for case in cases)


def test_gold_set_includes_multiple_risk_tiers() -> None:
    cases = load_gold_set()
    tiers = {case["expected_risk_tier"] for case in cases}
    assert REQUIRED_RISK_TIERS.issubset(tiers)


def test_normalize_article_label_handles_common_variants() -> None:
    assert normalize_article_label("Article 6") == "Article 6"
    assert normalize_article_label("Art. 6") == "Article 6"
    assert normalize_article_label("article 6") == "Article 6"
    assert normalize_article_label("Annex III") == "Annex III"
    assert normalize_article_label("ANNEX III") == "Annex III"
    assert normalize_article_label("Chapter V") == "Chapter V"
    assert normalize_article_label("chapter v") == "Chapter V"
    assert normalize_article_label("None") == ""
    assert normalize_article_label("") == ""


def test_parse_expected_articles_handles_semicolon_separated_values() -> None:
    parsed = parse_expected_articles("Article 6; Annex III")
    assert parsed == ["Article 6", "Annex III"]


def test_expected_articles_match_true_when_any_expected_article_is_retrieved() -> None:
    assert expected_articles_match("Article 6; Annex III", ["Annex III", "Article 10"])
    assert expected_articles_match("Article 50", ["Article 50"])


def test_expected_articles_match_false_when_no_expected_article_is_retrieved() -> None:
    assert not expected_articles_match("Article 50", ["Article 10", "Chapter V"])


def test_minimal_risk_cases_are_skipped_in_retrieval_evaluation() -> None:
    case = {
        "case_id": "C000",
        "system_name": "Demo",
        "description": "A classroom demo classifier.",
        "expected_risk_tier": "minimal-risk",
        "expected_articles": "None",
        "expected_domain": "",
        "source_type": "synthetic",
        "source_reference": "",
        "notes": "",
    }

    result = evaluate_retrieval_case(
        case,
        k=5,
        retriever="dense",
        retrieve_fn=lambda _description, _k: [],
    )

    assert result["skipped"] is True
    assert result["hit_at_3"] is False
    assert result["hit_at_5"] is False


def test_compute_hit_rate_ignores_skipped_cases() -> None:
    results = [
        {"skipped": True, "hit_at_5": False},
        {"skipped": False, "hit_at_5": True},
        {"skipped": False, "hit_at_5": False},
    ]
    assert compute_hit_rate(results, k=5) == 0.5


def test_compute_hit_rate_by_tier_groups_evaluable_cases() -> None:
    results = [
        {"skipped": False, "expected_risk_tier": "high-risk", "hit_at_5": True},
        {"skipped": False, "expected_risk_tier": "high-risk", "hit_at_5": False},
        {"skipped": False, "expected_risk_tier": "limited-risk", "hit_at_5": True},
        {"skipped": True, "expected_risk_tier": "minimal-risk", "hit_at_5": False},
    ]
    by_tier = compute_hit_rate_by_tier(results)
    assert by_tier["high-risk"] == 0.5
    assert by_tier["limited-risk"] == 1.0
    assert "minimal-risk" not in by_tier


def test_compute_latency_stats_reports_milliseconds() -> None:
    stats = compute_latency_stats([0.01, 0.02, 0.03])
    assert stats["mean_ms"] == 20.0
    assert stats["median_ms"] == 20.0
    assert stats["total_ms"] == 60.0


@pytest.fixture(scope="module")
def indexed_vectorstore(tmp_path_factory: pytest.TempPathFactory) -> Path:
    vectorstore_dir = tmp_path_factory.mktemp("eval_vectorstore")
    ingest_ai_act_index(vectorstore_dir=vectorstore_dir, rebuild=True)
    return vectorstore_dir


def test_run_eval_retrieval_mode_when_vectorstore_exists(
    indexed_vectorstore: Path,
    tmp_path: Path,
) -> None:
    results_path = tmp_path / "retrieval_eval_results.json"
    summary = run_retrieval_evaluation(
        k=5,
        retriever="dense",
        vectorstore_dir=indexed_vectorstore,
        results_path=results_path,
    )

    assert summary["mode"] == "retrieval"
    assert summary["retriever"] == "dense"
    assert summary["total_cases"] >= 25
    assert summary["evaluated_cases"] > 0
    assert summary["skipped_no_article_cases"] >= 5
    assert "latency" in summary
    assert results_path.is_file()


def test_run_eval_bm25_mode_without_vectorstore(tmp_path: Path) -> None:
    results_path = tmp_path / "retrieval_eval_results_bm25.json"
    summary = run_retrieval_evaluation(
        k=5,
        retriever="bm25",
        vectorstore_dir=tmp_path / "unused_vectorstore",
        results_path=results_path,
    )

    assert summary["retriever"] == "bm25"
    assert summary["evaluated_cases"] > 0
    assert results_path.is_file()


def test_run_eval_hybrid_mode_when_vectorstore_exists(
    indexed_vectorstore: Path,
    tmp_path: Path,
) -> None:
    results_path = tmp_path / "retrieval_eval_results_hybrid.json"
    summary = run_retrieval_evaluation(
        k=5,
        retriever="hybrid",
        vectorstore_dir=indexed_vectorstore,
        results_path=results_path,
    )

    assert summary["retriever"] == "hybrid"
    assert summary["evaluated_cases"] > 0
    assert results_path.is_file()


def test_run_eval_cli_supports_dense_retriever(
    indexed_vectorstore: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.evaluation.run_eval.VECTORSTORE_DIR", indexed_vectorstore)
    monkeypatch.setattr("app.kb.retriever.VECTORSTORE_DIR", indexed_vectorstore)
    exit_code = run_eval_main(
        [
            "--mode",
            "retrieval",
            "--retriever",
            "dense",
            "--k",
            "5",
        ]
    )
    assert exit_code == 0


def test_run_eval_cli_supports_bm25_retriever() -> None:
    exit_code = run_eval_main(
        [
            "--mode",
            "retrieval",
            "--retriever",
            "bm25",
            "--k",
            "5",
        ]
    )
    assert exit_code == 0


def test_run_eval_cli_supports_hybrid_retriever(
    indexed_vectorstore: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.evaluation.run_eval.VECTORSTORE_DIR", indexed_vectorstore)
    monkeypatch.setattr("app.kb.retriever.VECTORSTORE_DIR", indexed_vectorstore)
    exit_code = run_eval_main(
        [
            "--mode",
            "retrieval",
            "--retriever",
            "hybrid",
            "--k",
            "5",
        ]
    )
    assert exit_code == 0


def test_run_eval_invalid_retriever_fails_with_clear_error() -> None:
    with pytest.raises(ValueError, match="Unknown retriever 'invalid'"):
        run_retrieval_evaluation(retriever="invalid")


def test_run_eval_fails_gracefully_when_vectorstore_missing(tmp_path: Path) -> None:
    missing_dir = tmp_path / "missing_vectorstore"
    missing_dir.mkdir()

    with pytest.raises(FileNotFoundError, match="python -m app.kb.ingest_ai_act first"):
        run_retrieval_evaluation(vectorstore_dir=missing_dir)
