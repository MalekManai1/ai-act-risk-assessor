from app.pipeline.state import PipelineState


def profile_node(state: PipelineState) -> PipelineState:
    """Extract structured system profile from input description.

    TODO: LLM-based profiling with structured JSON output.
    """
    raise NotImplementedError("Profiling node not implemented yet")
