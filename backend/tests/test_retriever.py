"""Tests for curated KB loading, ingestion, and retrieval."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.kb.document_loader import (
    ARTICLES_DIR,
    REQUIRED_METADATA_FIELDS,
    chunk_document,
    load_curated_chunks,
    load_curated_documents,
    parse_markdown_document,
)
from app.kb.ingest_ai_act import ingest_ai_act_index
from app.kb.raw_source_loader import TXT_FILENAME
from app.kb.retriever import RETRIEVAL_METADATA_FIELDS, retrieve_ai_act_context

RECRUITMENT_QUERY = "AI system ranks job candidates for recruitment"
TRANSPARENCY_QUERY = "chatbot must inform users they are interacting with AI transparency"
HUMAN_OVERSIGHT_QUERY = "human oversight measures for high-risk AI systems"


@pytest.fixture(scope="module")
def indexed_vectorstore(tmp_path_factory: pytest.TempPathFactory) -> Path:
    vectorstore_dir = tmp_path_factory.mktemp("ai_act_vectorstore")
    ingest_ai_act_index(
        articles_dir=ARTICLES_DIR,
        vectorstore_dir=vectorstore_dir,
        rebuild=True,
    )
    return vectorstore_dir


def test_curated_kb_documents_can_be_loaded() -> None:
    documents = load_curated_documents()

    assert len(documents) == 13
    source_files = {document.source_file for document in documents}
    assert "annex_iii_high_risk_areas.md" in source_files
    assert "article_6_high_risk.md" in source_files


def test_metadata_is_parsed_correctly() -> None:
    sample_path = ARTICLES_DIR / "article_50_transparency.md"
    document = parse_markdown_document(sample_path)

    for field in REQUIRED_METADATA_FIELDS:
        assert document.metadata[field]

    assert document.metadata["article"] == "Article 50"
    assert document.metadata["type"] == "transparency"
    assert document.metadata["celex_id"] == "32024R1689"


def test_chunking_preserves_section_headings() -> None:
    document = parse_markdown_document(ARTICLES_DIR / "article_14_human_oversight.md")
    chunks = chunk_document(document)

    assert chunks
    assert any("## Exact legal text" in chunk.content for chunk in chunks)
    assert all(chunk.metadata["article"] == "Article 14" for chunk in chunks)


def test_ingestion_runs_without_crashing(indexed_vectorstore: Path) -> None:
    result = ingest_ai_act_index(
        articles_dir=ARTICLES_DIR,
        vectorstore_dir=indexed_vectorstore,
        rebuild=True,
    )

    assert result["documents_indexed"] == 13
    assert result["chunks_indexed"] > 0


def test_retrieval_returns_at_least_one_chunk(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context(
        RECRUITMENT_QUERY,
        k=3,
        vectorstore_dir=indexed_vectorstore,
    )

    assert len(results) >= 1


def test_returned_chunks_include_article_metadata(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context(
        RECRUITMENT_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )

    for result in results:
        for field in RETRIEVAL_METADATA_FIELDS:
            assert field in result
            assert result[field]
        assert "content" in result
        assert result["score"] is not None


def test_recruitment_query_retrieves_article_6_or_annex_iii(
    indexed_vectorstore: Path,
) -> None:
    results = retrieve_ai_act_context(
        RECRUITMENT_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Annex III" in articles or "Article 6" in articles


def test_transparency_query_retrieves_article_50(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context(
        TRANSPARENCY_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Article 50" in articles


def test_human_oversight_query_retrieves_article_14(indexed_vectorstore: Path) -> None:
    results = retrieve_ai_act_context(
        HUMAN_OVERSIGHT_QUERY,
        k=5,
        vectorstore_dir=indexed_vectorstore,
    )
    articles = {result["article"] for result in results}

    assert "Article 14" in articles


def test_raw_full_regulation_file_is_not_indexed() -> None:
    chunks = load_curated_chunks()
    source_files = {chunk.metadata["source_file"] for chunk in chunks}

    assert len(source_files) == 13
    assert TXT_FILENAME not in source_files
    assert all(path.endswith(".md") for path in source_files)
    assert all("eu_ai_act_2024_1689" not in path for path in source_files)


def test_missing_curated_directory_raises_clear_error(tmp_path: Path) -> None:
    missing_dir = tmp_path / "missing_articles"

    with pytest.raises(FileNotFoundError, match="Curated KB directory not found"):
        load_curated_documents(articles_dir=missing_dir)


def test_missing_metadata_raises_clear_error(tmp_path: Path) -> None:
    bad_file = tmp_path / "bad.md"
    bad_file.write_text(
        "---\narticle: \"Article 1\"\n---\n\n## Summary\nText\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="missing required metadata fields"):
        parse_markdown_document(bad_file)


def test_missing_vectorstore_raises_clear_message(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="python -m app.kb.ingest_ai_act"):
        retrieve_ai_act_context("test query", vectorstore_dir=tmp_path / "missing")
