from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.gap import GapFinding
from app.schemas.input import AssessmentInput
from app.schemas.obligation import Obligation
from app.schemas.profile import SystemProfile
from app.schemas.risk import RiskClassification


class ValidationStatus(str, Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    CORRECTED = "corrected"
    REJECTED = "rejected"


class HumanValidation(BaseModel):
    validation_status: ValidationStatus = Field(default=ValidationStatus.PENDING)
    validated_by: str | None = Field(default=None)
    corrections: list[dict[str, Any]] = Field(default_factory=list)
    notes: str | None = Field(default=None)
    timestamp: datetime | None = Field(default=None)


class AssessmentResult(BaseModel):
    assessment_id: str
    input: AssessmentInput
    profile: SystemProfile | None = None
    classification: RiskClassification | None = None
    obligations: list[Obligation] = Field(default_factory=list)
    gaps: list[GapFinding] = Field(default_factory=list)
    human_validation: HumanValidation | None = None
    report_path: str | None = None
    current_step: str = Field(default="pending")
    errors: list[str] = Field(default_factory=list)
    is_mock: bool = Field(default=False)


class AssessmentState(BaseModel):
    """LangGraph pipeline state — same logical fields as AssessmentResult."""

    assessment_id: str = ""
    input: AssessmentInput | None = None
    profile: SystemProfile | None = None
    classification: RiskClassification | None = None
    obligations: list[Obligation] = Field(default_factory=list)
    gaps: list[GapFinding] = Field(default_factory=list)
    human_validation: HumanValidation | None = None
    report_path: str | None = None
    current_step: str = "pending"
    errors: list[str] = Field(default_factory=list)
    is_mock: bool = False
    branch: str | None = Field(default=None, description="Pipeline routing branch (internal)")

    def to_result(self) -> AssessmentResult:
        if self.input is None:
            raise ValueError("AssessmentState.input is required to build AssessmentResult")
        return AssessmentResult(
            assessment_id=self.assessment_id,
            input=self.input,
            profile=self.profile,
            classification=self.classification,
            obligations=self.obligations,
            gaps=self.gaps,
            human_validation=self.human_validation,
            report_path=self.report_path,
            current_step=self.current_step,
            errors=self.errors,
            is_mock=self.is_mock,
        )


class ReportPlaceholderResponse(BaseModel):
    assessment_id: str
    is_mock: bool = True
    status: str
    message: str
