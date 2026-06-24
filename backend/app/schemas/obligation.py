from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Obligation(BaseModel):
    article: str = Field(..., description="AI Act article reference")
    title: str = Field(..., description="Obligation title")
    risk_tier: str = Field(..., description="Risk tier this obligation applies to")
    required_evidence: list[str] = Field(
        default_factory=list, description="Documentation required to demonstrate compliance"
    )
    severity: Severity = Field(default=Severity.MEDIUM)
    source: str = Field(..., description="Graph node or KB source reference")
