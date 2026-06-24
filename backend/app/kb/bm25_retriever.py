"""Lexical BM25 retrieval over curated AI Act chunks.

Only ``backend/app/kb/ai_act_articles/`` chunks are indexed. The raw regulation TXT is never indexed.
"""

from __future__ import annotations

import re
from typing import Any

from app.kb.document_loader import DocumentChunk, load_curated_chunks
from app.kb.retriever import _format_result

TOKEN_PATTERN = re.compile(r"[a-z0-9]+|[ivxlc]+")

_BM25IndexState: tuple[Any, list[DocumentChunk]] | None = None


def tokenize(text: str) -> list[str]:
    """Lowercase regex tokenization keeping numbers and roman numerals."""
    return TOKEN_PATTERN.findall(text.lower())


def _get_bm25_index() -> tuple[Any, list[DocumentChunk]]:
    global _BM25IndexState
    if _BM25IndexState is not None:
        return _BM25IndexState

    try:
        from rank_bm25 import BM25Okapi
    except ImportError as exc:
        raise ImportError(
            "rank-bm25 is required for BM25 retrieval. Install dependencies with: "
            "pip install -r requirements.txt"
        ) from exc

    chunks = load_curated_chunks()
    if not chunks:
        raise ValueError("No chunks produced from curated KB documents")

    tokenized_corpus = [tokenize(chunk.content) for chunk in chunks]
    _BM25IndexState = (BM25Okapi(tokenized_corpus), chunks)
    return _BM25IndexState


def _validate_query_and_k(query: str, k: int) -> str:
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Query must not be empty")
    if k < 1:
        raise ValueError("k must be at least 1")
    return normalized_query


def retrieve_ai_act_context_bm25_ranked(
    query: str,
    k: int = 5,
) -> list[tuple[str, dict[str, Any]]]:
    """Return BM25 hits as ``(chunk_id, result_dict)`` pairs for rank fusion."""
    normalized_query = _validate_query_and_k(query, k)
    bm25, chunks = _get_bm25_index()

    query_tokens = tokenize(normalized_query)
    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)
    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True,
    )

    ranked: list[tuple[str, dict[str, Any]]] = []
    for index in ranked_indices[:k]:
        score = float(scores[index])
        if score <= 0:
            continue

        chunk = chunks[index]
        result = _format_result(
            content=chunk.content,
            metadata=chunk.metadata,
            score=score,
        )
        result["retriever"] = "bm25"
        ranked.append((chunk.chunk_id, result))

    return ranked


def retrieve_ai_act_context_bm25(query: str, k: int = 5) -> list[dict[str, Any]]:
    """Retrieve citation-ready curated KB chunks using in-memory BM25."""
    return [result for _, result in retrieve_ai_act_context_bm25_ranked(query, k=k)]


def reset_bm25_index() -> None:
    """Clear the in-memory BM25 index (primarily for tests)."""
    global _BM25IndexState
    _BM25IndexState = None
