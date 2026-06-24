from enum import Enum

from pydantic import BaseModel, Field


class AutonomyLevel(str, Enum):
    MANUAL_ASSISTIVE = "manual_assistive"
    DECISION_SUPPORT = "decision_support"
    AUTONOMOUS = "autonomous"
    UNKNOWN = "unknown"


class EvidenceQuality(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SystemProfile(BaseModel):
    system_name: str | None = Field(default=None, description="Name of the AI system")
    purpose: str = Field(..., description="Intended purpose of the AI system")
    domain: str = Field(..., description="Application domain or sector")
    users: list[str] = Field(default_factory=list, description="Intended user groups")
    affected_persons: list[str] = Field(
        default_factory=list, description="Persons affected by system outputs"
    )
    input_data: list[str] = Field(default_factory=list, description="Input data types")
    output: str = Field(..., description="Primary system output")
    autonomy_level: AutonomyLevel = Field(
        default=AutonomyLevel.UNKNOWN,
        description="Degree of autonomy in decision-making",
    )
    deployment_context: str = Field(..., description="Deployment environment and context")
    evidence_quality: EvidenceQuality = Field(
        default=EvidenceQuality.LOW,
        description="Quality of evidence available for profiling",
    )
    missing_information: list[str] = Field(
        default_factory=list, description="Information gaps identified during profiling"
    )
