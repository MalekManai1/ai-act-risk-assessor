"""LangGraph pipeline orchestration.

TODO: LangGraph StateGraph with conditional branches:
  - Branch A: Art. 5 prohibited practice detected -> immediate human escalation
  - Branch B: low confidence or borderline case -> mandatory human review
  - Branch C: insufficient evidence -> information_missing, no invention
TODO: human validation gate via interrupt() before report generation.
"""


def build_assessment_graph():
    raise NotImplementedError("LangGraph pipeline not implemented yet")
