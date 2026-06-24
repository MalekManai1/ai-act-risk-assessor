import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.routes_assessment import build_mock_assessment_result
from app.schemas.input import AssessmentInput, InputType
from app.schemas.profile import AutonomyLevel, EvidenceQuality, SystemProfile
from app.schemas.report import AssessmentResult, AssessmentState
from app.schemas.risk import RiskClassification, RiskTier


# --- AssessmentInput ---


def test_valid_assessment_input() -> None:
    assessment_input = AssessmentInput(
        system_name="Demo Chatbot",
        description="A customer support chatbot used by bank employees.",
        input_type=InputType.TEXT,
    )

    assert assessment_input.system_name == "Demo Chatbot"
    assert assessment_input.input_type == InputType.TEXT
    assert assessment_input.created_at.tzinfo is not None


def test_assessment_input_defaults() -> None:
    assessment_input = AssessmentInput(description="Valid description text.")

    assert assessment_input.system_name is None
    assert assessment_input.input_type == InputType.TEXT
    assert assessment_input.source_filename is None


def test_assessment_input_rejects_empty_description() -> None:
    with pytest.raises(ValidationError, match="description must not be empty"):
        AssessmentInput(description="   ")


def test_assessment_input_strips_description() -> None:
    assessment_input = AssessmentInput(description="  Valid description.  ")
    assert assessment_input.description == "Valid description."


# --- RiskClassification ---


def test_valid_risk_classification() -> None:
    classification = RiskClassification(
        risk_tier=RiskTier.LIMITED_RISK,
        confidence=0.65,
        explanation="Based on retrieved context.",
    )

    assert classification.risk_tier == RiskTier.LIMITED_RISK
    assert classification.confidence == 0.65


def test_invalid_risk_tier_rejected() -> None:
    with pytest.raises(ValidationError):
        RiskClassification(risk_tier="invalid-tier")  # type: ignore[arg-type]


def test_confidence_must_be_between_zero_and_one() -> None:
    with pytest.raises(ValidationError):
        RiskClassification(confidence=1.5)

    with pytest.raises(ValidationError):
        RiskClassification(confidence=-0.1)


def test_unknown_risk_tier_requires_human_review() -> None:
    classification = RiskClassification(
        risk_tier=RiskTier.UNKNOWN,
        requires_human_review=False,
    )

    assert classification.requires_human_review is True


def test_all_risk_tier_enum_values() -> None:
    expected = {
        "prohibited",
        "high-risk",
        "limited-risk",
        "minimal-risk",
        "gpai",
        "unknown",
    }
    assert {tier.value for tier in RiskTier} == expected


# --- AssessmentResult ---


def test_mock_assessment_result_is_valid_schema() -> None:
    assessment_input = AssessmentInput(
        system_name="Demo Chatbot",
        description="A customer support chatbot used by bank employees.",
    )
    result = build_mock_assessment_result(assessment_input)

    assert isinstance(result, AssessmentResult)
    assert result.is_mock is True
    assert result.classification is not None
    assert result.classification.risk_tier == RiskTier.UNKNOWN
    assert result.classification.legal_basis == []
    assert result.obligations == []
    assert result.gaps == []
    assert result.human_validation is not None
    assert result.human_validation.validation_status.value == "pending"


def test_assessment_result_serializes_to_json() -> None:
    assessment_input = AssessmentInput(description="Valid system description here.")
    result = build_mock_assessment_result(assessment_input)
    payload = result.model_dump(mode="json")

    assert payload["is_mock"] is True
    assert payload["current_step"] == "mock_complete"
    assert payload["classification"]["risk_tier"] == "unknown"
    assert payload["input"]["input_type"] == "text"
    assert "assessment_id" in payload


def test_assessment_state_converts_to_result() -> None:
    assessment_input = AssessmentInput(description="Valid system description here.")
    state = AssessmentState(
        assessment_id="test-id",
        input=assessment_input,
        current_step="profiling",
        is_mock=True,
    )

    result = state.to_result()

    assert result.assessment_id == "test-id"
    assert result.input == assessment_input
    assert result.is_mock is True


def test_assessment_state_to_result_requires_input() -> None:
    state = AssessmentState(assessment_id="test-id")

    with pytest.raises(ValueError, match="input is required"):
        state.to_result()


def test_system_profile_required_fields() -> None:
    profile = SystemProfile(
        purpose="Support triage",
        domain="Banking",
        output="Ticket classification",
        deployment_context="Internal SaaS",
    )

    assert profile.autonomy_level == AutonomyLevel.UNKNOWN
    assert profile.evidence_quality == EvidenceQuality.LOW


# --- API endpoint ---


def test_create_assessment_endpoint_returns_mock(client: TestClient) -> None:
    response = client.post(
        "/api/assessments",
        json={
            "system_name": "Demo Chatbot",
            "description": "A customer support chatbot used by bank employees.",
            "input_type": "text",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_mock"] is True
    assert data["input"]["system_name"] == "Demo Chatbot"
    assert data["classification"]["risk_tier"] == "unknown"
    assert data["human_validation"]["validation_status"] == "pending"
    assert "assessment_id" in data


def test_create_assessment_rejects_empty_description(client: TestClient) -> None:
    response = client.post(
        "/api/assessments",
        json={"description": "   "},
    )

    assert response.status_code == 422


def test_create_assessment_accepts_optional_system_name(client: TestClient) -> None:
    response = client.post(
        "/api/assessments",
        json={"description": "An unnamed AI system used for document summarization."},
    )

    assert response.status_code == 200
    assert response.json()["input"]["system_name"] is None
