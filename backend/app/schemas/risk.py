from enum import Enum
from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator


class RiskTier(str, Enum):
    PROHIBITED = "prohibited"
    HIGH_RISK = "high-risk"
    LIMITED_RISK = "limited-risk"
    MINIMAL_RISK = "minimal-risk"
    GPAI = "gpai"
    UNKNOWN = "unknown"


class LegalCitation(BaseModel):
    article: str = Field(..., description="AI Act article reference, e.g. Art. 6")
    title: str = Field(..., description="Article or section title")
    source: str = Field(..., description="Source document identifier or URI")
    quote_or_summary: str = Field(..., description="Retrieved excerpt or summary")
    relevance: str = Field(..., description="Why this citation supports the classification")
    kb_version: str = Field(..., description="Knowledge base version at retrieval time")


class RiskClassification(BaseModel):
    risk_tier: RiskTier = Field(default=RiskTier.UNKNOWN)
    legal_basis: list[LegalCitation] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    borderline: bool = Field(default=False)
    requires_human_review: bool = Field(default=True)
    explanation: str = Field(default="", description="Classification rationale")

    @field_validator("confidence")
    @classmethod
    def confidence_in_range(cls, value: float) -> float:
        if not 0.0 <= value <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        return value

    @model_validator(mode="after")
    def require_human_review_for_unknown(self) -> Self:
        if self.risk_tier == RiskTier.UNKNOWN:
            self.requires_human_review = True
        return self
