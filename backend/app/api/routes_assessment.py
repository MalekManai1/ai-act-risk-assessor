from uuid import uuid4

from fastapi import APIRouter

from app.core.constants import MOCK_NOTE
from app.core.logging import get_logger
from app.schemas.input import AssessmentInput
from app.schemas.profile import AutonomyLevel, EvidenceQuality, SystemProfile
from app.schemas.report import AssessmentResult, HumanValidation, ValidationStatus
from app.schemas.risk import RiskClassification, RiskTier

router = APIRouter(prefix="/assessments", tags=["assessments"])
logger = get_logger(__name__)


def build_mock_assessment_result(assessment_input: AssessmentInput) -> AssessmentResult:
    """Build a clearly marked mock assessment result.

    TODO: wire LangGraph pipeline (profile -> classify -> obligations -> gaps -> human gate).
    """
    return AssessmentResult(
        assessment_id=str(uuid4()),
        input=assessment_input,
        profile=SystemProfile(
            system_name=assessment_input.system_name,
            purpose="MOCK — pending LLM profiling",
            domain="MOCK — not determined",
            users=[],
            affected_persons=[],
            input_data=[],
            output="MOCK — not determined",
            autonomy_level=AutonomyLevel.UNKNOWN,
            deployment_context="MOCK — not determined",
            evidence_quality=EvidenceQuality.LOW,
            missing_information=["Profiling not yet implemented"],
        ),
        classification=RiskClassification(
            risk_tier=RiskTier.UNKNOWN,
            legal_basis=[],
            confidence=0.0,
            borderline=False,
            requires_human_review=True,
            explanation=f"MOCK — RAG classification not implemented. {MOCK_NOTE}",
        ),
        obligations=[],
        gaps=[],
        human_validation=HumanValidation(
            validation_status=ValidationStatus.PENDING,
            notes="MOCK — awaiting consultant validation before report generation",
        ),
        report_path=None,
        current_step="mock_complete",
        errors=[],
        is_mock=True,
    )


@router.post("", response_model=AssessmentResult)
def create_assessment(assessment_input: AssessmentInput) -> AssessmentResult:
    logger.info(
        "Received assessment request (type=%s, system=%s)",
        assessment_input.input_type.value,
        assessment_input.system_name,
    )
    # TODO: invoke LangGraph pipeline instead of returning mock data
    result = build_mock_assessment_result(assessment_input)
    logger.info("Returning mock assessment: %s", result.assessment_id)
    return result
