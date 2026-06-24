from app.pipeline.state import PipelineState


def human_gate_node(state: PipelineState) -> PipelineState:
    """Mandatory human validation gate before report generation.

    TODO: LangGraph interrupt() — consultant validates/corrects tier, articles, gaps.
    """
    raise NotImplementedError("Human validation gate not implemented yet")
