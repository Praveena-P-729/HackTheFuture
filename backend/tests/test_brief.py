"""Tests for Module 07 structured project brief generation."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.main import app
from app.schemas.brief import (
    AIBriefPayload,
    BriefBudget,
    BriefItem,
    BriefItemStatus,
    BriefSections,
    BriefTimeline,
    ContentSource,
    ProjectTitleField,
)

client = TestClient(app)


def _sample_brief_request(project_title: str = "") -> dict:
    return {
        "original_request": (
            "I need a modern e-commerce website with user login and payment integration."
        ),
        "project_title": project_title,
        "analysis": {
            "request_id": "req-123",
            "original_request": (
                "I need a modern e-commerce website with user login and payment integration."
            ),
            "project_overview": "E-commerce website with login and payments.",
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
                    "reason": "Design style unspecified.",
                    "clarification_needed": "Reference sites and colour palette.",
                    "suggested_clarification": "Ask for examples.",
                }
            ],
            "missing_information": [
                {
                    "category": "Budget",
                    "description": "Budget not provided.",
                    "why_it_matters": "Determines scope.",
                    "status": "to_be_confirmed",
                }
            ],
        },
        "clarification_questions": [
            {
                "question_id": "Q001",
                "question": "What is your expected project budget?",
                "category": "Budget",
                "priority": "high",
                "reason": "No budget was specified.",
                "related_issue": "Project budget",
                "source_type": "missing_information",
                "source_reference": "Budget",
            },
            {
                "question_id": "Q002",
                "question": "What is your expected project budget?",
                "category": "Budget",
                "priority": "high",
                "reason": "Duplicate question.",
                "related_issue": "Project budget",
                "source_type": "missing_information",
                "source_reference": "Budget",
            },
        ],
    }


def _mock_ai_brief() -> AIBriefPayload:
    return AIBriefPayload(
        project_title=ProjectTitleField(
            value="Modern E-Commerce Website", source=ContentSource.AI_SUGGESTED
        ),
        project_type="E-commerce Web Application",
        project_overview="A web application for browsing products and completing online purchases.",
        main_objective="Enable customers to log in and make online payments.",
        intended_outcome="Launch a reliable online storefront.",
        sections=BriefSections(
            confirmed_requirements=[
                BriefItem(
                    id="c1",
                    title="Payment Integration",
                    description="Support online payments.",
                    status=BriefItemStatus.CONFIRMED,
                    evidence="payment integration",
                    source=ContentSource.CLIENT_PROVIDED,
                ),
                BriefItem(
                    id="c2",
                    title="Inventory Alerts",
                    description="Fabricated confirmed requirement.",
                    status=BriefItemStatus.CONFIRMED,
                    evidence="automatic warehouse alerts",  # Not in original request!
                    source=ContentSource.CLIENT_PROVIDED,
                ),
            ],
            functional_requirements=[
                BriefItem(
                    id="f1",
                    title="User Login",
                    description="Allow customers to sign in.",
                    status=BriefItemStatus.CONFIRMED,
                    evidence="user login",
                    source=ContentSource.CLIENT_PROVIDED,
                )
            ],
            timeline=BriefTimeline(),
            budget=BriefBudget(),
        ),
    )


def test_generate_brief_success_and_evidence_verification() -> None:
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        return_value=_mock_ai_brief(),
    ):
        response = client.post(
            "/api/requests/req-123/generate-brief",
            json=_sample_brief_request(),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["project_title"]["source"] == "ai_suggested"
    assert data["generation_status"] == "completed"

    confirmed = data["sections"]["confirmed_requirements"]
    assert confirmed[0]["status"] == "confirmed"
    assert confirmed[0]["evidence"] == "payment integration"
    # Unsupported evidence must be downgraded to unclear
    assert confirmed[1]["status"] == "unclear"
    assert confirmed[1]["evidence"] == ""

    # Duplicate Module 6 question should be removed
    assert len(data["sections"]["clarification_questions"]) == 1
    assert data["sections"]["clarification_questions"][0]["question_id"] == "Q001"


def test_generate_brief_preserves_client_title() -> None:
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        return_value=_mock_ai_brief(),
    ):
        response = client.post(
            "/api/requests/req-123/generate-brief",
            json=_sample_brief_request(project_title="Acme Storefront"),
        )

    assert response.status_code == 200
    title = response.json()["data"]["project_title"]
    assert title["value"] == "Acme Storefront"
    assert title["source"] == "client_provided"


def test_generate_brief_rejects_empty_request() -> None:
    payload = _sample_brief_request()
    payload["original_request"] = "   "
    response = client.post("/api/requests/req-123/generate-brief", json=payload)
    assert response.status_code == 422


def test_generate_brief_provider_unavailable_503() -> None:
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        side_effect=AIProviderUnavailableError("Provider unavailable."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-brief",
            json=_sample_brief_request(),
        )
    assert response.status_code == 503


def test_generate_brief_timeout_504() -> None:
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        side_effect=AIProviderTimeoutError("Timed out."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-brief",
            json=_sample_brief_request(),
        )
    assert response.status_code == 504


def test_generate_brief_invalid_ai_response_502() -> None:
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        side_effect=InvalidAIResponseError("Invalid brief."),
    ):
        response = client.post(
            "/api/requests/req-123/generate-brief",
            json=_sample_brief_request(),
        )
    assert response.status_code == 502
