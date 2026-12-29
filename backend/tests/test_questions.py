"""Tests for Module 06 client clarification question generation."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.main import app
from app.schemas.questions import (
    AIQuestionsPayload,
    ClarificationQuestion,
    QuestionPriority,
    QuestionSourceType,
)

client = TestClient(app)


def _sample_payload() -> dict:
    return {
        "original_request": (
            "I need a modern e-commerce website with user login and payment integration."
        ),
        "analysis": {
            "request_id": "req-123",
            "original_request": (
                "I need a modern e-commerce website with user login and payment integration."
            ),
            "project_overview": "E-commerce website",
            "project_type": "E-commerce Web Application",
            "requirements": [
                {
                    "title": "Payment Integration",
                    "category": "Integrations",
                    "description": "Support online payments.",
                    "status": "confirmed",
                    "evidence": "payment integration",
                    "confidence": 0.98,
                }
            ],
            "vague_statements": [
                {
                    "phrase": "modern e-commerce website",
                    "reason": "Design style is not specified.",
                    "clarification_needed": "Preferred layout and reference sites.",
                    "suggested_clarification": "Ask for 2-3 reference sites.",
                }
            ],
            "missing_information": [
                {
                    "category": "Deadline",
                    "description": "No target completion date is provided.",
                    "why_it_matters": "Required for milestone planning.",
                    "status": "to_be_confirmed",
                }
            ],
        },
    }


def test_generate_questions_success_and_deduplication() -> None:
    mock_questions = AIQuestionsPayload(
        questions=[
            ClarificationQuestion(
                question_id="Q99",
                question="What is your target completion date for the website?",
                category="Timeline",
                priority=QuestionPriority.HIGH,
                reason="No delivery date was mentioned.",
                related_issue="Project deadline",
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference="Deadline",
            ),
            ClarificationQuestion(
                question_id="Q98",
                question="  What is your target completion date for the website?  ",
                category="Timeline",
                priority=QuestionPriority.HIGH,
                reason="Duplicate question should be removed.",
                related_issue="Project deadline",
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference="Deadline",
            ),
            ClarificationQuestion(
                question_id="Q97",
                question="Which payment provider would you like to use (such as Stripe or PayPal)?",
                category="Technical",
                priority=QuestionPriority.MEDIUM,
                reason="Payment integration is confirmed, but the gateway is unspecified.",
                related_issue="Payment gateway choice",
                source_type=QuestionSourceType.UNCLEAR_REQUIREMENT,
                source_reference="payment integration",
            ),
            ClarificationQuestion(
                question_id="Q96",
                question="Will you need ongoing maintenance after launch?",
                category="Maintenance and Support",
                priority=QuestionPriority.LOW,
                reason="Post-launch support expectations are not mentioned.",
                related_issue="Post-launch maintenance",
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference="Maintenance",
            ),
        ]
    )

    with patch(
        "app.services.question_service.generate_questions_with_ai",
        return_value=mock_questions,
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["request_id"] == "req-123"
    assert body["data"]["total_questions"] == 3
    questions = body["data"]["questions"]
    assert [q["question_id"] for q in questions] == ["Q001", "Q002", "Q003"]
    assert [q["priority"] for q in questions] == ["high", "medium", "low"]


def test_generate_questions_empty_output() -> None:
    with patch(
        "app.services.question_service.generate_questions_with_ai",
        return_value=AIQuestionsPayload(questions=[]),
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["total_questions"] == 0
    assert body["data"]["questions"] == []


def test_generate_questions_rejects_empty_request() -> None:
    payload = _sample_payload()
    payload["original_request"] = "   "
    response = client.post("/api/requests/req-123/generate-questions", json=payload)
    assert response.status_code == 422


def test_generate_questions_invalid_priority_rejected() -> None:
    with patch(
        "app.ai.question_generator.call_llm_json",
        return_value={
            "questions": [
                {
                    "question_id": "Q001",
                    "question": "What is the budget?",
                    "category": "Budget",
                    "priority": "urgent",  # Invalid enum
                    "reason": "Missing budget.",
                    "related_issue": "Budget",
                    "source_type": "missing_information",
                    "source_reference": "Budget",
                }
            ]
        },
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 502


def test_generate_questions_provider_unavailable_503() -> None:
    with patch(
        "app.services.question_service.generate_questions_with_ai",
        side_effect=AIProviderUnavailableError("AI provider is not configured."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 503


def test_generate_questions_timeout_504() -> None:
    with patch(
        "app.services.question_service.generate_questions_with_ai",
        side_effect=AIProviderTimeoutError("Timed out."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 504


def test_generate_questions_invalid_ai_response_502() -> None:
    with patch(
        "app.services.question_service.generate_questions_with_ai",
        side_effect=InvalidAIResponseError("Invalid format."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-questions",
            json=_sample_payload(),
        )

    assert response.status_code == 502
