"""Local embedding helpers for the curated AI Act vector index."""

from __future__ import annotations

from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"

SENTENCE_TRANSFORMERS_INSTALL_MESSAGE = (
    "sentence-transformers is required for AI Act vector indexing and retrieval. "
    "Install dependencies with: pip install -r requirements.txt"
)


class SentenceTransformerEmbeddingFunction(EmbeddingFunction[Documents]):
    """Chroma-compatible embedding function using sentence-transformers."""

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise ImportError(SENTENCE_TRANSFORMERS_INSTALL_MESSAGE) from exc

        self._model_name = model_name
        self._model = SentenceTransformer(model_name)

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = self._model.encode(
            list(input),
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()
