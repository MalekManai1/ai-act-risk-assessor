from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.obligation import Severity


class GapStatus(str, Enum):
    MET = "met"
    PARTIAL = "partial"
    MISSING = "missing"
    NOT_APPLICABLE = "not_applicable"


class GapFinding(BaseModel):
    obligation_article: str = Field(..., description="Related obligation article reference")
    obligation_title: str = Field(..., description="Related obligation title")
    status: GapStatus = Field(default=GapStatus.MISSING)
    severity: Severity = Field(default=Severity.MEDIUM)
    evidence_found: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    recommendation: str = Field(default="")
    requires_human_review: bool = Field(default=True)
