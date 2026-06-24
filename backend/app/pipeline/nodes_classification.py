from app.pipeline.state import PipelineState


def classification_node(state: PipelineState) -> PipelineState:
    """Classify AI Act risk tier using RAG with citations.

    TODO: retrieve relevant articles, classify tier, attach citations with metadata.
    """
    raise NotImplementedError("Classification node not implemented yet")
