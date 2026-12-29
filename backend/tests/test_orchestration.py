"""Tests for Module 13 central orchestration endpoint POST /api/workflow/run."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.config import get_settings
from app.db import init_db
from app.main import app
from app.schemas.analysis import (
    AIAnalysisPayload,
    ExtractedRequirement,
    MissingInformation,
    VagueStatement,
)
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
from app.schemas.questions import (
    AIQuestionsPayload,
    ClarificationQuestion,
    QuestionPriority,
    QuestionSourceType,
)
from app.schemas.request import MAX_REQUEST_LENGTH

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_orchestration_db(tmp_path, monkeypatch):
    db_file = tmp_path / "orchestration_test.db"
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    init_db(str(db_file))
    yield


def test_orchestrate_rule_based_without_persistence() -> None:
    original = (
        "Build a modern web portal where patients can book appointments online "
        "and doctors can view their daily schedule. Launch fast."
    )
    res = client.post(
        "/api/workflow/run",
        json={
            "project_request": f"  {original}  ",
            "project_title": "Clinic Orchestrated",
            "mode": "rule_based",
            "save_to_history": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    data = body["data"]
    assert data["mode"] == "rule_based"
    assert data["original_request"] == original
    assert data["saved_brief_id"] is None
    assert data["brief"]["project_title"]["value"] == "Clinic Orchestrated"
    assert data["brief"]["project_title"]["source"] == "client_provided"
    assert data["brief"]["request_id"] == data["request_id"]
    assert data["questions"]["request_id"] == data["request_id"]
    assert data["analysis"]["request_id"] == data["request_id"]

    stage_map = {s["stage"]: s["status"] for s in data["stages"]}
    assert stage_map == {
        "request_intake": "completed",
        "requirement_analysis": "completed",
        "clarification_questions": "completed",
        "project_brief_generation": "completed",
        "persist_brief": "skipped",
    }
    assert data["total_duration_ms"] >= 0.0

    # Evidence integrity: every confirmed requirement & deliverable quotes source text
    for req in data["analysis"]["requirements"]:
        if req["status"] == "confirmed":
            assert req["evidence"].lower() in original.lower()
    for deliv in data["brief"]["sections"]["deliverables"]:
        if deliv["status"] == "confirmed":
            assert deliv["evidence"].lower() in original.lower()


def test_orchestrate_rule_based_with_persistence() -> None:
    res = client.post(
        "/api/workflow/run",
        json={
            "project_request": "I need an e-commerce website with payment integration.",
            "project_title": "Persisted Orchestrated Brief",
            "mode": "rule_based",
            "save_to_history": True,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["saved_brief_id"]
    stage_map = {s["stage"]: s["status"] for s in data["stages"]}
    assert stage_map["persist_brief"] == "completed"

    fetched = client.get(f"/api/briefs/{data['saved_brief_id']}")
    assert fetched.status_code == 200
    assert fetched.json()["data"]["project_title"] == "Persisted Orchestrated Brief"


def test_orchestrate_ai_mode_mocked_pipeline() -> None:
    original = "I need a modern website with user login and payment integration."

    mock_analysis = AIAnalysisPayload(
        project_overview="Website with login and payments.",
        project_type="Website",
        requirements=[
            ExtractedRequirement(
                title="Payment Integration",
                category="Integrations",
                description="Accept online payments.",
                status="confirmed",
                evidence="payment integration",
                confidence=0.98,
            )
        ],
        vague_statements=[
            VagueStatement(
                phrase="modern website",
                reason="Design style unspecified.",
                clarification_needed="Reference websites.",
            )
        ],
        missing_information=[
            MissingInformation(
                category="Budget",
                description="No budget stated.",
                why_it_matters="Defines scope.",
                status="to_be_confirmed",
            )
        ],
    )
    mock_questions = AIQuestionsPayload(
        questions=[
            ClarificationQuestion(
                question_id="Q1",
                question="What is your target budget?",
                category="Budget",
                priority=QuestionPriority.HIGH,
                reason="Budget omitted.",
                related_issue="Budget",
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference="Budget",
            )
        ]
    )
    mock_brief = AIBriefPayload(
        project_title=ProjectTitleField(
            value="Online Store", source=ContentSource.AI_SUGGESTED
        ),
        project_type="Website",
        project_overview="Website with login and payments.",
        sections=BriefSections(
            confirmed_requirements=[
                BriefItem(
                    id="c1",
                    title="Payment Integration",
                    description="Accept online payments.",
                    status=BriefItemStatus.CONFIRMED,
                    evidence="payment integration",
                    source=ContentSource.CLIENT_PROVIDED,
                )
            ],
            timeline=BriefTimeline(),
            budget=BriefBudget(),
        ),
    )

    with (
        patch("app.services.analysis_service.analyze_with_ai", return_value=mock_analysis),
        patch(
            "app.services.question_service.generate_questions_with_ai",
            return_value=mock_questions,
        ),
        patch(
            "app.services.brief_service.generate_brief_with_ai",
            return_value=mock_brief,
        ),
    ):
        res = client.post(
            "/api/workflow/run",
            json={"project_request": original, "mode": "ai"},
        )

    assert res.status_code == 200
    data = res.json()["data"]
    assert data["mode"] == "ai"
    assert data["questions"]["questions"][0]["question_id"] == "Q001"
    assert data["brief"]["sections"]["clarification_questions"][0]["question_id"] == "Q001"


def test_orchestrate_validation_errors() -> None:
    assert client.post("/api/workflow/run", json={"project_request": "   "}).status_code == 422
    assert (
        client.post(
            "/api/workflow/run",
            json={"project_request": "x" * (MAX_REQUEST_LENGTH + 1)},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/workflow/run",
            json={"project_request": "Build a site.", "mode": "unknown"},
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "exc,expected_status",
    [
        (AIProviderUnavailableError("Provider unconfigured."), 503),
        (AIProviderTimeoutError("Provider timed out."), 504),
        (InvalidAIResponseError("Malformed AI response."), 502),
    ],
)
def test_orchestrate_ai_error_mapping(exc, expected_status) -> None:
    with patch("app.services.analysis_service.analyze_with_ai", side_effect=exc):
        res = client.post(
            "/api/workflow/run",
            json={"project_request": "Build a portfolio website.", "mode": "ai"},
        )
    assert res.status_code == expected_status
