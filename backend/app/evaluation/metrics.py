"""Evaluation metrics for retrieval and future classification tasks."""

from __future__ import annotations

import re

_ARTICLE_NUMBER_PATTERN = re.compile(r"^article\s+(\d+)$", re.IGNORECASE)
_ARTICLE_SHORT_PATTERN = re.compile(r"^art\.?\s+(\d+)$", re.IGNORECASE)
_ANNEX_PATTERN = re.compile(r"^annex\s+([ivxlc]+)$", re.IGNORECASE)
_CHAPTER_PATTERN = re.compile(r"^chapter\s+([ivxlc]+)$", re.IGNORECASE)

_ROMAN_MAP = {
    "I": "I",
    "II": "II",
    "III": "III",
    "IV": "IV",
    "V": "V",
    "VI": "VI",
    "VII": "VII",
    "VIII": "VIII",
    "IX": "IX",
    "X": "X",
}


def normalize_article_label(value: str) -> str:
    """Normalize article labels for comparison across gold set and retrieval metadata."""
    stripped = value.strip()
    if not stripped:
        return ""

    lowered = stripped.lower()
    if lowered in {"none", "n/a", "na", "null"}:
        return ""

    collapsed = re.sub(r"\s+", " ", stripped)

    chapter_match = _CHAPTER_PATTERN.match(collapsed)
    if chapter_match:
        roman = chapter_match.group(1).upper()
        return f"Chapter {_ROMAN_MAP.get(roman, roman)}"

    annex_match = _ANNEX_PATTERN.match(collapsed)
    if annex_match:
        roman = annex_match.group(1).upper()
        return f"Annex {_ROMAN_MAP.get(roman, roman)}"

    article_match = _ARTICLE_NUMBER_PATTERN.match(collapsed)
    if article_match:
        return f"Article {article_match.group(1)}"

    short_match = _ARTICLE_SHORT_PATTERN.match(collapsed)
    if short_match:
        return f"Article {short_match.group(1)}"

    if collapsed.startswith("Chapter V / Article"):
        return collapsed

    return collapsed


def parse_expected_articles(value: str) -> list[str]:
    """Parse semicolon-separated expected article labels from the gold set."""
    if not value or not value.strip():
        return []

    labels: list[str] = []
    for part in value.split(";"):
        normalized = normalize_article_label(part)
        if normalized and normalized not in labels:
            labels.append(normalized)

    return labels


def expected_articles_match(expected: str, retrieved_articles: list[str]) -> bool:
    """Return True when any expected article appears in retrieved article labels."""
    expected_labels = parse_expected_articles(expected)
    if not expected_labels:
        return False

    retrieved_labels = {
        normalize_article_label(article)
        for article in retrieved_articles
        if normalize_article_label(article)
    }

    return any(label in retrieved_labels for label in expected_labels)


def _case_is_evaluable(result: dict) -> bool:
    return not result.get("skipped", False)


def compute_hit_rate(results: list[dict], k: int | None = None) -> float:
    """Compute hit-rate over evaluable cases.

    When ``k`` is provided, use ``hit_at_{k}`` fields. Otherwise use ``hit``.
    """
    evaluable = [result for result in results if _case_is_evaluable(result)]
    if not evaluable:
        return 0.0

    if k is not None:
        key = f"hit_at_{k}"
        hits = sum(1 for result in evaluable if result.get(key, False))
    else:
        hits = sum(1 for result in evaluable if result.get("hit", False))

    return hits / len(evaluable)


def compute_latency_stats(timings_seconds: list[float]) -> dict[str, float]:
    """Compute simple latency statistics from per-case timings in seconds."""
    if not timings_seconds:
        return {
            "mean_ms": 0.0,
            "median_ms": 0.0,
            "total_ms": 0.0,
        }

    sorted_timings = sorted(timings_seconds)
    middle = len(sorted_timings) // 2
    if len(sorted_timings) % 2 == 0:
        median_seconds = (sorted_timings[middle - 1] + sorted_timings[middle]) / 2
    else:
        median_seconds = sorted_timings[middle]

    total_seconds = sum(sorted_timings)
    return {
        "mean_ms": (total_seconds / len(sorted_timings)) * 1000,
        "median_ms": median_seconds * 1000,
        "total_ms": total_seconds * 1000,
    }


def compute_hit_rate_by_tier(results: list[dict]) -> dict[str, float]:
    """Compute hit-rate@5 grouped by expected risk tier for evaluable cases."""
    tier_results: dict[str, list[dict]] = {}
    for result in results:
        if not _case_is_evaluable(result):
            continue
        tier = str(result.get("expected_risk_tier", "unknown"))
        tier_results.setdefault(tier, []).append(result)

    return {
        tier: compute_hit_rate(cases, k=5)
        for tier, cases in sorted(tier_results.items())
    }
