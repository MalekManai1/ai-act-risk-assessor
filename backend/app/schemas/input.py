from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class InputType(str, Enum):
    TEXT = "text"
    PDF = "pdf"
    MODEL_CARD = "model_card"


class AssessmentInput(BaseModel):
    system_name: str | None = Field(default=None, max_length=200)
    description: str = Field(..., max_length=10000)
    input_type: InputType = Field(default=InputType.TEXT)
    source_filename: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("description")
    @classmethod
    def description_not_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("description must not be empty")
        return stripped
