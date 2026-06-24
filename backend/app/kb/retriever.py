"""Semantic retrieval over the curated AI Act vector store.

Usage:
    python -m app.kb.retriever "AI system ranks job candidates for recruitment"
    python -m app.kb.retriever --retriever hybrid "AI system ranks job candidates"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from app.kb.ingest_ai_act import COLLECTION_NAME, EMBEDDING_MODEL, VECTORSTORE_DIR

RETRIEVAL_METADATA_FIELDS: tuple[str, ...] = (
    "article",
    "title",
    "risk_tier",
    "type",
    "source",
    "source_url",
    "celex_id",
    "kb_version",
)

RETRIEVER_CHOICES: tuple[str, ...] = ("dense", "bm25", "hybrid")

VECTORSTORE_MISSING_MESSAGE = (
    "Vector index not found. Build it with:\n"
    "  python -m app.kb.ingest_ai_act"
)


def _distance_to_score(distance: float | None) -> float | None:
    if distance is None:
        return None
    if distance <= 1.0:
        return max(0.0, 1.0 - distance)
    return 1.0 / (1.0 + distance)


def _get_collection(vectorstore_dir: Path):
    if not vectorstore_dir.is_dir():
        raise FileNotFoundError(VECTORSTORE_MISSING_MESSAGE)

    try:
        import chromadb
    except ImportError as exc:
        raise ImportError(
            "chromadb is required for retrieval. Install dependencies with: "
            "pip install -r requirements.txt"
        ) from exc

    try:
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    except ImportError as exc:
        raise ImportError(
            "chromadb embedding utilities are required for retrieval. "
            "Install dependencies with: pip install -r requirements.txt"
        ) from exc

    client = chromadb.PersistentClient(path=str(vectorstore_dir))
    embedding_function = SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)

    try:
        return client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_function,
        )
    except (ValueError, Exception) as exc:
        raise FileNotFoundError(VECTORSTORE_MISSING_MESSAGE) from exc


def _format_result(
    content: str,
    metadata: dict[str, Any],
    score: float | None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "content": content,
        "score": score,
    }
    for field in RETRIEVAL_METADATA_FIELDS:
        value = metadata.get(field)
        if value is None or value == "":
            raise ValueError(f"Retrieved chunk is missing metadata field '{field}'")
        result[field] = str(value)
    return result


def retrieve_ai_act_context_dense_ranked(
    query: str,
    k: int = 5,
    *,
    vectorstore_dir: Path = VECTORSTORE_DIR,
) -> list[tuple[str, dict[str, Any]]]:
    """Return dense hits as ``(chunk_id, result_dict)`` pairs for rank fusion."""
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Query must not be empty")
    if k < 1:
        raise ValueError("k must be at least 1")

    collection = _get_collection(vectorstore_dir)
    results = collection.query(query_texts=[normalized_query], n_results=k)

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]
    chunk_ids = results.get("ids", [[]])[0]

    ranked: list[tuple[str, dict[str, Any]]] = []
    for chunk_id, content, metadata, distance in zip(
        chunk_ids,
        documents,
        metadatas,
        distances,
        strict=False,
    ):
        if not chunk_id or not content or not metadata:
            continue
        result = _format_result(
            content=content,
            metadata=metadata,
            score=_distance_to_score(distance),
        )
        result["retriever"] = "dense"
        ranked.append((chunk_id, result))

    return ranked


def retrieve_ai_act_context(
    query: str,
    k: int = 5,
    *,
    vectorstore_dir: Path = VECTORSTORE_DIR,
) -> list[dict[str, Any]]:
    """Retrieve citation-ready curated KB chunks for a query using dense embeddings."""
    return [
        result
        for _, result in retrieve_ai_act_context_dense_ranked(
            query,
            k=k,
            vectorstore_dir=vectorstore_dir,
        )
    ]


def retrieve_ai_act_context_by_method(
    query: str,
    k: int = 5,
    *,
    retriever: str = "dense",
    vectorstore_dir: Path = VECTORSTORE_DIR,
) -> list[dict[str, Any]]:
    """Dispatch retrieval to dense, BM25, or hybrid backends."""
    normalized_retriever = retriever.strip().lower()
    if normalized_retriever not in RETRIEVER_CHOICES:
        choices = ", ".join(RETRIEVER_CHOICES)
        raise ValueError(f"Unknown retriever '{retriever}'. Choose one of: {choices}")

    if normalized_retriever == "dense":
        return retrieve_ai_act_context(query, k=k, vectorstore_dir=vectorstore_dir)

    if normalized_retriever == "bm25":
        from app.kb.bm25_retriever import retrieve_ai_act_context_bm25

        return retrieve_ai_act_context_bm25(query, k=k)

    from app.kb.hybrid_retriever import retrieve_ai_act_context_hybrid

    return retrieve_ai_act_context_hybrid(
        query,
        k=k,
        vectorstore_dir=vectorstore_dir,
    )


def retrieve_relevant_articles(
    query: str,
    top_k: int = 5,
    *,
    vectorstore_dir: Path = VECTORSTORE_DIR,
) -> list[dict[str, Any]]:
    """Backward-compatible alias for retrieval."""
    return retrieve_ai_act_context(query, k=top_k, vectorstore_dir=vectorstore_dir)


def _build_retriever_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Retrieve curated AI Act KB context")
    parser.add_argument(
        "--retriever",
        choices=list(RETRIEVER_CHOICES),
        default="dense",
        help="Retrieval method (default: dense)",
    )
    parser.add_argument(
        "-k",
        type=int,
        default=5,
        help="Number of chunks to retrieve (default: 5)",
    )
    parser.add_argument(
        "query",
        nargs="+",
        help="Natural-language query text",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_retriever_parser().parse_args(argv)
    query = " ".join(args.query).strip()

    if args.k < 1:
        print("ERROR: -k must be at least 1", file=sys.stderr)
        return 1

    try:
        results = retrieve_ai_act_context_by_method(
            query,
            k=args.k,
            retriever=args.retriever,
        )
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ImportError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not results:
        print("No results returned.")
        return 0

    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
