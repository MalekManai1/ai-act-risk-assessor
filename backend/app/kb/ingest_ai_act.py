"""Build the local Chroma vector index over curated AI Act Markdown articles.

Usage:
    python -m app.kb.ingest_ai_act

Only ``backend/app/kb/ai_act_articles/`` is indexed. The full raw regulation is not indexed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from app.kb.document_loader import (
    ARTICLES_DIR,
    DocumentChunk,
    load_curated_chunks,
    load_curated_documents,
)

KB_DIR = Path(__file__).parent
VECTORSTORE_DIR = KB_DIR.parent.parent / "data" / "vectorstore" / "ai_act"
COLLECTION_NAME = "ai_act_curated"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def _get_embedding_function():
    try:
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    except ImportError as exc:
        raise ImportError(
            "chromadb is required for ingestion. Install dependencies with: "
            "pip install -r requirements.txt"
        ) from exc

    try:
        return SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
    except Exception as exc:
        raise ImportError(
            "Failed to load sentence-transformers embedding model "
            f"'{EMBEDDING_MODEL}'. Install dependencies with: pip install -r requirements.txt"
        ) from exc


def _get_chroma_client(vectorstore_dir: Path):
    try:
        import chromadb
    except ImportError as exc:
        raise ImportError(
            "chromadb is required for ingestion. Install dependencies with: "
            "pip install -r requirements.txt"
        ) from exc

    vectorstore_dir.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(vectorstore_dir))


def ingest_ai_act_index(
    *,
    articles_dir: Path = ARTICLES_DIR,
    vectorstore_dir: Path = VECTORSTORE_DIR,
    rebuild: bool = True,
) -> dict[str, Any]:
    """Load curated Markdown, chunk, and persist to the local Chroma vector store."""
    documents = load_curated_documents(articles_dir=articles_dir)
    chunks = load_curated_chunks(articles_dir=articles_dir)

    if not chunks:
        raise ValueError("No chunks produced from curated KB documents")

    client = _get_chroma_client(vectorstore_dir)
    embedding_function = _get_embedding_function()

    if rebuild:
        try:
            client.delete_collection(COLLECTION_NAME)
        except (ValueError, Exception):
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function,
        metadata={"source": "curated_ai_act_kb", "embedding_model": EMBEDDING_MODEL},
    )

    collection.add(
        ids=[chunk.chunk_id for chunk in chunks],
        documents=[chunk.content for chunk in chunks],
        metadatas=[chunk.metadata for chunk in chunks],
    )

    return {
        "articles_dir": str(articles_dir),
        "vectorstore_dir": str(vectorstore_dir),
        "collection_name": COLLECTION_NAME,
        "documents_indexed": len(documents),
        "chunks_indexed": len(chunks),
        "embedding_model": EMBEDDING_MODEL,
    }


def main() -> int:
    try:
        result = ingest_ai_act_index()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ImportError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("AI Act curated KB indexed successfully.")
    print(f"  Articles dir:       {result['articles_dir']}")
    print(f"  Vectorstore path:   {result['vectorstore_dir']}")
    print(f"  Collection:         {result['collection_name']}")
    print(f"  Embedding model:    {result['embedding_model']}")
    print(f"  Documents indexed:  {result['documents_indexed']}")
    print(f"  Chunks indexed:     {result['chunks_indexed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
