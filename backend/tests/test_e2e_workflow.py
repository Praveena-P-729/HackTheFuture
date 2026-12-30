"""End-to-end integration test covering Modules 4 through 9."""

from io import BytesIO
from unittest.mock import patch

import pytest
from docx import Document
from fastapi.testclient import TestClient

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

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Ensure E2E test uses an isolated SQLite database."""
    db_file = tmp_path / "e2e_app.db"
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    init_db(str(db_file))
    yield


def test_complete_end_to_end_workflow() -> None:
    original_request = (
        "I need a modern e-commerce website with user login, product listings, "
        "payment integration, and an admin dashboard. I need it completed quickly."
    )

    # Module 4: Request Intake
    intake_res = client.post(
        "/api/requests/analyze",
        json={"project_request": f"  {original_request}  "},
    )
    assert intake_res.status_code == 200
    assert intake_res.json()["data"]["original_request"] == original_request

    # Module 5: AI Requirement Analysis
    mock_analysis = AIAnalysisPayload(
        project_overview="E-commerce website with login, product catalog, payments, and admin dashboard.",
        project_type="E-commerce Web Application",
        requirements=[
            ExtractedRequirement(
                title="Payment Integration",
                category="Integrations",
                description="Support online checkout payments.",
                status="confirmed",
                evidence="payment integration",
                confidence=0.98,
            )
        ],
        vague_statements=[
            VagueStatement(
                phrase="modern e-commerce website",
                reason="Design style is unspecified.",
                clarification_needed="Preferred visual style and reference sites.",
                suggested_clarification="Request 2-3 reference websites.",
            )
        ],
        missing_information=[
            MissingInformation(
                category="Budget",
                description="Budget is not provided.",
                why_it_matters="Defines scope and architecture.",
                status="to_be_confirmed",
            )
        ],
    )
    with patch("app.services.analysis_service.analyze_with_ai", return_value=mock_analysis):
        ai_res = client.post(
            "/api/requests/analyze-ai",
            json={"project_request": original_request},
        )
    assert ai_res.status_code == 200
    analysis_data = ai_res.json()["data"]
    request_id = analysis_data["request_id"]

    # Module 6: Clarification Question Generation
    mock_questions = AIQuestionsPayload(
        questions=[
            ClarificationQuestion(
                question_id="Q1",
                question="What is your target budget range for this project?",
                category="Budget",
                priority=QuestionPriority.HIGH,
                reason="No budget was provided.",
                related_issue="Budget",
                source_type=QuestionSourceType.MISSING_INFORMATION,
                source_reference="Budget",
            )
        ]
    )
    with patch(
        "app.services.question_service.generate_questions_with_ai",
        return_value=mock_questions,
    ):
        q_res = client.post(
            f"/api/requests/{request_id}/generate-questions",
            json={"original_request": original_request, "analysis": analysis_data},
        )
    assert q_res.status_code == 200
    questions = q_res.json()["data"]["questions"]
    assert len(questions) == 1

    # Module 7: Structured Project Brief Generation
    mock_brief = AIBriefPayload(
        project_title=ProjectTitleField(
            value="E-Commerce Website", source=ContentSource.AI_SUGGESTED
        ),
        project_type="E-commerce Web Application",
        project_overview="Online store with login, catalog, payments, and admin dashboard.",
        main_objective="Enable online sales.",
        intended_outcome="Launch a reliable storefront.",
        sections=BriefSections(
            confirmed_requirements=[
                BriefItem(
                    id="c1",
                    title="Payment Integration",
                    description="Support online payments.",
                    status=BriefItemStatus.CONFIRMED,
                    evidence="payment integration",
                    source=ContentSource.CLIENT_PROVIDED,
                )
            ],
            timeline=BriefTimeline(),
            budget=BriefBudget(),
        ),
    )
    with patch(
        "app.services.brief_service.generate_brief_with_ai",
        return_value=mock_brief,
    ):
        brief_res = client.post(
            f"/api/requests/{request_id}/generate-brief",
            json={
                "original_request": original_request,
                "project_title": "",
                "analysis": analysis_data,
                "clarification_questions": questions,
            },
        )
    assert brief_res.status_code == 200
    generated_brief = brief_res.json()["data"]
    assert generated_brief["sections"]["clarification_questions"][0]["question_id"] == "Q001"

    # Module 9: Save Brief
    save_res = client.post(
        "/api/briefs",
        json={"brief": generated_brief, "user_modified": False, "generation_status": "completed"},
    )
    assert save_res.status_code == 201
    saved_id = save_res.json()["data"]["id"]

    # Simulate user edit & Update in Module 9
    edited_brief = dict(generated_brief)
    edited_brief["project_title"] = {
        "value": "Acme Online Store (Edited)",
        "source": "user_edited",
    }
    update_res = client.put(
        f"/api/briefs/{saved_id}",
        json={"brief": edited_brief, "user_modified": True, "generation_status": "completed"},
    )
    assert update_res.status_code == 200
    latest_brief = update_res.json()["data"]["structured_brief"]

    # Module 8: Export PDF & Word using latest saved edited brief
    pdf_res = client.post(f"/api/requests/{request_id}/export/pdf", json=latest_brief)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    docx_res = client.post(f"/api/requests/{request_id}/export/docx", json=latest_brief)
    assert docx_res.status_code == 200
    doc = Document(BytesIO(docx_res.content))
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "Acme Online Store (Edited)" in full_text

    # Module 9: Search & Delete
    search_res = client.get("/api/briefs?search=acme").json()["data"]
    assert search_res["total"] == 1
    assert client.delete(f"/api/briefs/{saved_id}").status_code == 204
    assert client.get(f"/api/briefs/{saved_id}").status_code == 404
