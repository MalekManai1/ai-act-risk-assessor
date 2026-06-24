"""Hybrid dense + BM25 retrieval with Reciprocal Rank Fusion."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.kb.bm25_retriever import retrieve_ai_act_context_bm25_ranked
from app.kb.ingest_ai_act import VECTORSTORE_DIR
from app.kb.retriever import retrieve_ai_act_context_dense_ranked

RRF_K = 60


def _validate_query_and_k(query: str, k: int) -> str:
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Query must not be empty")
    if k < 1:
        raise ValueError("k must be at least 1")
    return normalized_query


def reciprocal_rank_fusion(
    ranked_lists: list[list[tuple[str, dict[str, Any]]]],
    *,
    rrf_k: int = RRF_K,
) -> list[tuple[str, dict[str, Any], float]]:
    """Fuse ranked chunk lists using Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    best_result: dict[str, dict[str, Any]] = {}
    best_rank: dict[str, int] = {}

    for ranked in ranked_lists:
        for rank, (chunk_id, result) in enumerate(ranked, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + (1.0 / (rrf_k + rank))
            if chunk_id not in best_result or rank < best_rank[chunk_id]:
                best_result[chunk_id] = result
                best_rank[chunk_id] = rank

    fused = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [(chunk_id, best_result[chunk_id], score) for chunk_id, score in fused]


def retrieve_ai_act_context_hybrid(
    query: str,
    k: int = 5,
    *,
    dense_k: int = 10,
    bm25_k: int = 10,
    vectorstore_dir: Path = VECTORSTORE_DIR,
) -> list[dict[str, Any]]:
    """Retrieve curated KB chunks by fusing dense and BM25 rankings with RRF."""
    normalized_query = _validate_query_and_k(query, k)
    if dense_k < 1:
        raise ValueError("dense_k must be at least 1")
    if bm25_k < 1:
        raise ValueError("bm25_k must be at least 1")

    dense_ranked = retrieve_ai_act_context_dense_ranked(
        normalized_query,
        k=dense_k,
        vectorstore_dir=vectorstore_dir,
    )
    bm25_ranked = retrieve_ai_act_context_bm25_ranked(normalized_query, k=bm25_k)
    fused = reciprocal_rank_fusion([dense_ranked, bm25_ranked])

    results: list[dict[str, Any]] = []
    for _, base_result, rrf_score in fused[:k]:
        result = dict(base_result)
        result["retriever"] = "hybrid"
        result["rrf_score"] = rrf_score
        results.append(result)

    return results
