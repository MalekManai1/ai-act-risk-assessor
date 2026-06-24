from fastapi import APIRouter

from app.core.logging import get_logger
from app.schemas.report import ReportPlaceholderResponse

router = APIRouter(prefix="/reports", tags=["reports"])
logger = get_logger(__name__)


@router.get("/{assessment_id}", response_model=ReportPlaceholderResponse)
def get_report(assessment_id: str) -> ReportPlaceholderResponse:
    """Return a placeholder report status.

    TODO: ReportLab PDF generation after human validation gate.
    """
    logger.info("Report requested for assessment: %s", assessment_id)
    return ReportPlaceholderResponse(
        assessment_id=assessment_id,
        is_mock=True,
        status="not_generated",
        message="Report generation not implemented yet. Human validation gate required first.",
    )
