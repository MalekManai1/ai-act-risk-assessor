from app.pipeline.state import PipelineState


def report_node(state: PipelineState) -> PipelineState:
    """Generate dated PDF report after human validation.

    TODO: invoke reports.generator with date, KB version, disclaimer, evidence table.
    """
    raise NotImplementedError("Report node not implemented yet")
