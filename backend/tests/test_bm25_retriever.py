"""Tests for BM25 retrieval over the curated AI Act KB."""

from __future__ import annotations

from app.kb.document_loader import load_curated_chunks
from app.kb.raw_source_loader import TXT_FILENAME
from app.kb.retriever import RETRIEVAL_METADATA_FIELDS
from app.kb.bm25_retriever import retrieve_ai_act_context_bm25

RECRUITMENT_QUERY = "AI system ranks job candidates for recruitment"
TRANSPARENCY_QUERY = "chatbot must inform users they are interacting with AI transparency"


def test_bm25_returns_results() -> None:
    results = retrieve_ai_act_context_bm25(RECRUITMENT_QUERY, k=3)
    assert len(results) >= 1


def test_bm25_results_include_citation_metadata() -> None:
    results = retrieve_ai_act_context_bm25(RECRUITMENT_QUERY, k=5)

    for result in results:
        for field in RETRIEVAL_METADATA_FIELDS:
            assert field in result
            assert result[field]
        assert "content" in result
        assert result["score"] is not None
        assert result["retriever"] == "bm25"


def test_bm25_recruitment_query_retrieves_article_6_or_annex_iii() -> None:
    results = retrieve_ai_act_context_bm25(RECRUITMENT_QUERY, k=5)
    articles = {result["article"] for result in results}

    assert "Annex III" in articles or "Article 6" in articles


def test_bm25_chatbot_query_retrieves_article_50() -> None:
    results = retrieve_ai_act_context_bm25(TRANSPARENCY_QUERY, k=5)
    articles = {result["article"] for result in results}

    assert "Article 50" in articles


def test_bm25_raw_regulation_is_not_indexed() -> None:
    chunks = load_curated_chunks()
    source_files = {chunk.metadata["source_file"] for chunk in chunks}

    assert len(source_files) == 13
    assert TXT_FILENAME not in source_files
    assert all(path.endswith(".md") for path in source_files)
    assert all("eu_ai_act_2024_1689" not in path for path in source_files)
