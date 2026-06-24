from app.pipeline.state import PipelineState


def gap_analysis_node(state: PipelineState) -> PipelineState:
    """Compare provided documentation against mapped obligations.

    TODO: detect gaps; return information_missing when evidence is insufficient.
    """
    raise NotImplementedError("Gap analysis node not implemented yet")
