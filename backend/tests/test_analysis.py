"""Tests for Module 05 AI requirement analysis endpoint and evidence verification."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.main import app
from app.schemas.analysis import (
    AIAnalysisPayload,
    ExtractedRequirement,
    MissingInformation,
    VagueStatement,
)
from app.schemas.request import MAX_REQUEST_LENGTH

client = TestClient(app)


def test_ecommerce_analysis_with_verified_evidence() -> None:
    mock_payload = AIAnalysisPayload(
        project_overview="E-commerce website with user login, product listings, payment integration, and admin dashboard.",
        project_type="E-commerce Web Application",
        requirements=[
            ExtractedRequirement(
                title="Payment Integration",
                category="Integrations",
                description="Support online payment processing.",
                status="confirmed",
                evidence="payment integration",
                confidence=0.98,
            ),
            ExtractedRequirement(
                title="User Login",
                category="Functional Requirements",
                description="Allow users to sign in.",
                status="confirmed",
                evidence="user login",
                confidence=0.97,
            ),
            ExtractedRequirement(
                title="Modern Design",
                category="Design Requirements",
                description="Modern look and feel.",
                status="unclear",
                evidence="modern e-commerce website",
                confidence=0.85,
            ),
        ],
        vague_statements=[
            VagueStatement(
                phrase="modern e-commerce website",
                reason="Preferred design style and visual references are not specified.",
                clarification_needed="Preferred layout, colour palette, and reference sites.",
                suggested_clarification="Ask the client for 2-3 reference websites.",
            )
        ],
        missing_information=[
            MissingInformation(
                category="Budget",
                description="No budget range is specified.",
                why_it_matters="Determines scope, hosting tier, and payment gateway choices.",
                status="to_be_confirmed",
            )
        ],
    )

    with patch("app.services.analysis_service.analyze_with_ai", return_value=mock_payload):
        response = client.post(
            "/api/requests/analyze-ai",
            json={
                "project_request": (
                    "I need a modern e-commerce website with user login, product listings, "
                    "payment integration, and an admin dashboard. I need it completed quickly."
                )
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Project request analyzed successfully"
    assert body["data"]["project_type"] == "E-commerce Web Application"
    assert body["data"]["requirements"][0]["status"] == "confirmed"
    assert body["data"]["requirements"][0]["evidence"] == "payment integration"
    assert body["data"]["missing_information"][0]["status"] == "to_be_confirmed"


def test_unverified_confirmed_evidence_is_downgraded_to_unclear() -> None:
    mock_payload = AIAnalysisPayload(
        project_overview="Mobile app",
        project_type="Mobile Application",
        requirements=[
            ExtractedRequirement(
                title="Offline Sync",
                category="Technical Requirements",
                description="App should work offline.",
                status="confirmed",
                evidence="works offline without internet",  # Not in original request!
                confidence=0.92,
            )
        ],
        vague_statements=[],
        missing_information=[],
    )

    with patch("app.services.analysis_service.analyze_with_ai", return_value=mock_payload):
        response = client.post(
            "/api/requests/analyze-ai",
            json={"project_request": "I need a mobile app for booking fitness classes."},
        )

    assert response.status_code == 200
    req = response.json()["data"]["requirements"][0]
    assert req["status"] == "unclear"
    assert req["evidence"] == ""


def test_empty_request_rejected_on_analyze_ai() -> None:
    response = client.post("/api/requests/analyze-ai", json={"project_request": "   "})
    assert response.status_code == 422


def test_oversized_request_rejected_on_analyze_ai() -> None:
    response = client.post(
        "/api/requests/analyze-ai",
        json={"project_request": "x" * (MAX_REQUEST_LENGTH + 1)},
    )
    assert response.status_code == 422


def test_ai_provider_unavailable_returns_503() -> None:
    with patch(
        "app.services.analysis_service.analyze_with_ai",
        side_effect=AIProviderUnavailableError("AI analysis provider is not configured."),
    ):
        response = client.post(
            "/api/requests/analyze-ai",
            json={"project_request": "Build a simple portfolio website."},
        )

    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


def test_ai_provider_timeout_returns_504() -> None:
    with patch(
        "app.services.analysis_service.analyze_with_ai",
        side_effect=AIProviderTimeoutError("AI analysis timed out."),
    ):
        response = client.post(
            "/api/requests/analyze-ai",
            json={"project_request": "Build a booking portal."},
        )

    assert response.status_code == 504


def test_invalid_ai_response_returns_502() -> None:
    with patch(
        "app.services.analysis_service.analyze_with_ai",
        side_effect=InvalidAIResponseError("AI provider returned an invalid analysis format."),
    ):
        response = client.post(
            "/api/requests/analyze-ai",
            json={"project_request": "Build an analytics dashboard."},
        )

    assert response.status_code == 502
