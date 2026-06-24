from app.pipeline.state import PipelineState


def obligations_node(state: PipelineState) -> PipelineState:
    """Map applicable obligations via deterministic graph traversal.

    TODO: traverse RiskTier -> Domain -> Article -> Obligation using graph_loader.
    """
    raise NotImplementedError("Obligations node not implemented yet")
