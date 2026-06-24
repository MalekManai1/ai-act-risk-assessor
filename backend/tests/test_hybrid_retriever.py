"""Tests for hybrid dense + BM25 retrieval."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.kb.ingest_ai_act import ingest_ai_act_index
from app.kb.document_loader import ARTICLES_DIR
from app.kb.retriever import RETRIEVAL_METADATA_FIELDS
from app.kb.hybrid_retriever import retrieve_ai_act_context_hybrid

RECRUITMENT_QUERY = "AI system ranks job candidates for recruitment"
TRANSPARENCY_QUERY = "chatbot must inform users they are interacting with AI transparency"
PROHIBITED_QUERY = (
    "A municipality explores an AI system that scores residents based on social behaviour "
    "over time and links the score to access to public services."
)
GPAI_QUERY = (
    "A technology company releases a general-purpose text generation model that can be "
    "integrated into many downstream applications."
)


@pytest.fixture(scope="module")
def indexed_vectorstore(tmp_path_factory: pytest.TempPathFactory) -> Path:
    vectorstore_dir = tmp_path_factory.mktemp("hybrid_vectorstore")
    ingest_ai_act_index(
        articles_dir=ARTICLES_DIR,
        vectorstore_dir=vectorstore_dir,
        rebuild=True,
    )
    return vectorstore_dir


def test_hybrid_returns_results(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        RECRUITMENT_QUERY,
        k=3,
        vectorstore_dir=indexed_vectorstore,
    )
    assert len(results) >= 1


def test_hybrid_preserves_metadata(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        RECRUITMENT_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )

    for result in results:
        for field in RETRIEVAL_METADATA_FIELDS:
            assert field in result
            assert result[field]
        assert "content" in result
        assert result["rrf_score"] is not None


def test_hybrid_result_contains_retriever_field(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        RECRUITMENT_QUERY,
        k=3,
        vectorstore_dir=indexed_vectorstore,
    )

    assert all(result["retriever"] == "hybrid" for result in results)


def test_hybrid_recruitment_query_retrieves_article_6_or_annex_iii(
    indexed_vectorstore: Path,
) -> None:
    results = retrieve_ai_act_context_hybrid(
        RECRUITMENT_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Annex III" in articles or "Article 6" in articles


def test_hybrid_chatbot_query_retrieves_article_50(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        TRANSPARENCY_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Article 50" in articles


def test_hybrid_prohibited_query_retrieves_article_5(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        PROHIBITED_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Article 5" in articles


def test_hybrid_gpai_query_retrieves_chapter_v(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context_hybrid(
        GPAI_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert any(article.startswith("Chapter V") for article in articles)
