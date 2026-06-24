"""Tests for deterministic obligations graph loading and mapping."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.kb.graph_loader import (
    GRAPH_PATH,
    get_obligations_for_risk,
    load_obligations_graph,
    validate_graph_schema,
)
from app.schemas.obligation import Obligation

HIGH_RISK_ARTICLES = tuple(f"Article {number}" for number in range(9, 16))


@pytest.fixture(scope="module")
def graph() -> dict:
    loaded = load_obligations_graph()
    validate_graph_schema(loaded)
    return loaded


def test_obligations_graph_file_exists() -> None:
    assert GRAPH_PATH.is_file()


def test_graph_loads_successfully(graph: dict) -> None:
    assert graph["version"]
    assert graph["source"] == "Regulation (EU) 2024/1689"
    assert set(graph["risk_tiers"]) == {
        "prohibited",
        "high-risk",
        "limited-risk",
        "minimal-risk",
        "gpai",
    }


def test_graph_schema_is_valid(graph: dict) -> None:
    assert validate_graph_schema(graph) is True


def test_high_risk_returns_articles_9_to_15(graph: dict) -> None:
    obligations = get_obligations_for_risk("high-risk", graph=graph)
    articles = [obligation.article for obligation in obligations]

    assert len(obligations) == 7
    assert articles == list(HIGH_RISK_ARTICLES)


def test_limited_risk_returns_article_50(graph: dict) -> None:
    obligations = get_obligations_for_risk("limited-risk", graph=graph)

    assert len(obligations) == 1
    assert obligations[0].article == "Article 50"
    assert "Transparency" in obligations[0].title


def test_prohibited_returns_article_5(graph: dict) -> None:
    obligations = get_obligations_for_risk("prohibited", graph=graph)

    assert len(obligations) == 1
    assert obligations[0].article == "Article 5"
    assert "escalation" in obligations[0].title.lower()


def test_minimal_risk_returns_no_mandatory_obligations(graph: dict) -> None:
    obligations = get_obligations_for_risk("minimal-risk", graph=graph)
    assert obligations == []


def test_gpai_returns_chapter_v_placeholder_obligations(graph: dict) -> None:
    obligations = get_obligations_for_risk("gpai", graph=graph)
    titles = [obligation.title for obligation in obligations]

    assert len(obligations) == 4
    assert any("Model documentation" in title for title in titles)
    assert any("Copyright policy summary" in title for title in titles)
    assert any("Transparency documentation" in title for title in titles)
    assert any("Systemic risk evaluation" in title for title in titles)
    assert all(obligation.article.startswith("Chapter V") for obligation in obligations)


def test_invalid_risk_tier_raises_value_error(graph: dict) -> None:
    with pytest.raises(ValueError, match="Unknown risk tier 'unknown'"):
        get_obligations_for_risk("unknown", graph=graph)


@pytest.mark.parametrize(
    "risk_tier",
    ["prohibited", "high-risk", "limited-risk", "minimal-risk", "gpai"],
)
def test_returned_obligations_validate_against_schema(
    graph: dict,
    risk_tier: str,
) -> None:
    obligations = get_obligations_for_risk(risk_tier, graph=graph)

    for obligation in obligations:
        assert isinstance(obligation, Obligation)
        validated = Obligation.model_validate(obligation.model_dump())
        assert validated == obligation


def test_validate_graph_schema_rejects_missing_tier(graph: dict) -> None:
    invalid = json.loads(json.dumps(graph))
    del invalid["gpai"]

    with pytest.raises(ValueError, match="Risk tier 'gpai'"):
        validate_graph_schema(invalid)


def test_validate_graph_schema_rejects_missing_obligation_field(graph: dict) -> None:
    invalid = json.loads(json.dumps(graph))
    del invalid["limited-risk"]["default_obligations"][0]["severity"]

    with pytest.raises(ValueError, match="missing required obligation fields"):
        validate_graph_schema(invalid)


def test_high_risk_domain_merges_additional_obligations(graph: dict) -> None:
    obligations = get_obligations_for_risk("high-risk", domain="biometrics", graph=graph)
    titles = [obligation.title for obligation in obligations]

    assert len(obligations) >= 7
    assert any("biometric identification logs" in title.lower() for title in titles)


def test_unknown_domain_raises_value_error(graph: dict) -> None:
    with pytest.raises(ValueError, match="Unknown Annex III domain"):
        get_obligations_for_risk("high-risk", domain="unknown-domain", graph=graph)


def test_domain_on_non_high_risk_raises_value_error(graph: dict) -> None:
    with pytest.raises(ValueError, match="only supported for 'high-risk'"):
        get_obligations_for_risk("limited-risk", domain="employment", graph=graph)


def test_load_obligations_graph_raises_for_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError, match="Obligations graph not found"):
        load_obligations_graph(missing)


def test_minimal_risk_optional_recommendations_are_not_mandatory(graph: dict) -> None:
    recommendations = graph["minimal-risk"]["optional_recommendations"]
    obligations = get_obligations_for_risk("minimal-risk", graph=graph)

    assert len(recommendations) >= 1
    assert obligations == []

    for entry in recommendations:
        Obligation.model_validate(entry)
