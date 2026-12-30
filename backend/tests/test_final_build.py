"""Final Build tests: rule-based fallback, contradictions, health AI flag, rate limiting."""

from io import BytesIO

import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import init_db
from app.main import app, create_application

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_final_db(tmp_path, monkeypatch):
    db_file = tmp_path / "final_build_app.db"
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    init_db(str(db_file))
    yield


def test_health_reports_ai_configured_without_leaking_key(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "")
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["ai_configured"] is False
    assert body["fallback_available"] is True

    monkeypatch.setattr(settings, "ai_api_key", "super-secret-value-123")
    res2 = client.get("/api/v1/health")
    assert res2.status_code == 200
    assert res2.json()["ai_configured"] is True
    assert "super-secret-value-123" not in res2.text


def test_invalid_mode_parameter_rejected() -> None:
    res = client.post(
        "/api/requests/analyze-ai?mode=invalid",
        json={"project_request": "Build a website."},
    )
    assert res.status_code == 422


def test_rule_based_full_e2e_workflow_without_api_key(monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "")

    original_request = (
        "Build a modern web portal for our clinic where patients can book appointments online "
        "and doctors can view their daily schedule. It should be fast, easy to use on mobile, "
        "and send reminders. We want to launch sometime next month."
    )

    # Default AI mode still honestly returns 503 when unconfigured
    ai_res = client.post(
        "/api/requests/analyze-ai",
        json={"project_request": original_request},
    )
    assert ai_res.status_code == 503

    # Explicit rule_based mode works end-to-end with verified evidence
    analyze_res = client.post(
        "/api/requests/analyze-ai?mode=rule_based",
        json={"project_request": original_request},
    )
    assert analyze_res.status_code == 200
    analysis = analyze_res.json()["data"]
    request_id = analysis["request_id"]

    # Every confirmed requirement MUST contain exact verbatim evidence
    confirmed = [r for r in analysis["requirements"] if r["status"] == "confirmed"]
    assert len(confirmed) >= 3
    for req in confirmed:
        assert req["evidence"]
        assert req["evidence"].lower() in original_request.lower()

    # Vague phrases detected
    vague_phrases = {v["phrase"].lower() for v in analysis["vague_statements"]}
    assert "modern" in vague_phrases
    assert "fast" in vague_phrases

    # Missing budget/deadline marked to_be_confirmed
    missing_cats = {m["category"] for m in analysis["missing_information"]}
    assert "Budget" in missing_cats
    assert "Deadline / Timeline" in missing_cats

    # Step 2: Rule-based clarification questions
    q_res = client.post(
        f"/api/requests/{request_id}/generate-questions?mode=rule_based",
        json={"original_request": original_request, "analysis": analysis},
    )
    assert q_res.status_code == 200
    questions = q_res.json()["data"]["questions"]
    assert len(questions) >= 3
    assert questions[0]["question_id"] == "Q001"

    # Step 3: Rule-based structured brief
    brief_res = client.post(
        f"/api/requests/{request_id}/generate-brief?mode=rule_based",
        json={
            "original_request": original_request,
            "project_title": "Clinic Portal Demo",
            "analysis": analysis,
            "clarification_questions": questions,
        },
    )
    assert brief_res.status_code == 200
    brief = brief_res.json()["data"]
    assert brief["project_title"]["value"] == "Clinic Portal Demo"
    assert brief["project_title"]["source"] == "client_provided"
    assert brief["sections"]["budget"]["amount_or_range"] == "To be confirmed"
    assert brief["sections"]["timeline"]["expected_deadline"] == "To be confirmed"

    # Confirmed deliverables all carry verbatim evidence
    for deliv in brief["sections"]["deliverables"]:
        if deliv["status"] == "confirmed":
            assert deliv["evidence"].lower() in original_request.lower()

    # Step 4: Save, edit, update, export PDF & DOCX, delete
    save_res = client.post(
        "/api/briefs",
        json={"brief": brief, "user_modified": False, "generation_status": "completed"},
    )
    assert save_res.status_code == 201
    brief_id = save_res.json()["data"]["id"]

    pdf_res = client.post(f"/api/requests/{request_id}/export/pdf", json=brief)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    docx_res = client.post(f"/api/requests/{request_id}/export/docx", json=brief)
    assert docx_res.status_code == 200
    doc = Document(BytesIO(docx_res.content))
    assert "Clinic Portal Demo" in "\n".join(p.text for p in doc.paragraphs)

    assert client.delete(f"/api/briefs/{brief_id}").status_code == 204


def test_rule_based_detects_contradictory_requirements() -> None:
    contradictory = (
        "Build a very simple, free platform with no login required, "
        "but include user login and payment integration for enterprise teams."
    )
    res = client.post(
        "/api/requests/analyze-ai?mode=rule_based",
        json={"project_request": contradictory},
    )
    assert res.status_code == 200
    reqs = res.json()["data"]["requirements"]
    unclear_titles = [r["title"] for r in reqs if r["status"] == "unclear"]
    assert "Conflicting Authentication Requirements" in unclear_titles
    assert "Conflicting Monetisation / Payment Scope" in unclear_titles
    assert "Conflicting Complexity Scope" in unclear_titles


def test_rule_based_handles_vague_minimal_request_without_inventing_facts() -> None:
    res = client.post(
        "/api/requests/analyze-ai?mode=rule_based",
        json={"project_request": "Build a modern website for my business quickly."},
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert any(m["category"] == "Budget" for m in data["missing_information"])
    assert any(m["category"] == "Deadline / Timeline" for m in data["missing_information"])
    for req in data["requirements"]:
        if req["status"] == "confirmed":
            assert req["evidence"].lower() in "build a modern website for my business quickly."


def test_rate_limiter_blocks_excessive_bursts() -> None:
    isolated_app = create_application()
    rl_client = TestClient(isolated_app)
    statuses = [rl_client.get("/api/v1/health").status_code for _ in range(125)]
    assert statuses[0] == 200
    assert 429 in statuses
