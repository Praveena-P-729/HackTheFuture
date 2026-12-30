"""Tests for Module 08 PDF and Word (.docx) project brief exports."""

from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.utils.filename import build_export_filename

client = TestClient(app)


def _sample_brief_payload(title: str = "E-Commerce & Retail Portal (v2)") -> dict:
    return {
        "request_id": "req-export-001",
        "original_request": (
            "I need an e-commerce website with login, payment integration & admin dashboard."
        ),
        "project_title": {
            "value": title,
            "source": "user_edited",
        },
        "project_type": "E-commerce Web Application",
        "project_overview": "User-edited overview with special chars: <fast>, & secure!",
        "main_objective": "Sell products online reliably.",
        "intended_outcome": "Launch a responsive web store.",
        "sections": {
            "confirmed_requirements": [
                {
                    "id": "req-c-1",
                    "title": "Payment Integration",
                    "description": "Support online checkout payments.",
                    "status": "confirmed",
                    "evidence": "payment integration",
                    "note": "",
                    "source": "client_provided",
                }
            ],
            "unclear_requirements": [],
            "missing_requirements": [],
            "functional_requirements": [],
            "non_functional_requirements": [],
            "design_requirements": [],
            "technical_requirements": [],
            "user_roles": [],
            "timeline": {
                "start_date": "To be confirmed",
                "expected_deadline": "To be confirmed",
                "milestones": [],
                "delivery_expectations": "To be confirmed",
            },
            "budget": {
                "amount_or_range": "To be confirmed",
                "payment_expectations": "To be confirmed",
                "constraints": "To be confirmed",
            },
            "deliverables": [],
            "constraints": [],
            "acceptance_criteria": [],
            "clarification_questions": [
                {
                    "question_id": "Q001",
                    "question": "Which payment gateway do you prefer?",
                    "category": "Technical",
                    "priority": "high",
                    "reason": "Gateway provider not specified.",
                    "related_issue": "Payment gateway",
                    "source_type": "unclear_requirement",
                    "source_reference": "payment integration",
                }
            ],
        },
        "generation_status": "completed",
    }


def test_filename_sanitization() -> None:
    assert (
        build_export_filename("../../E-Commerce & Portal!!", "pdf")
        == "E_Commerce_Portal_Project_Brief.pdf"
    )
    assert build_export_filename("   ", "docx") == "Project_Project_Brief.docx"


def test_export_pdf_success() -> None:
    response = client.post(
        "/api/requests/req-export-001/export/pdf",
        json=_sample_brief_payload(),
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "E_Commerce_Retail_Portal_v2_Project_Brief.pdf" in response.headers[
        "content-disposition"
    ]
    assert response.content.startswith(b"%PDF-")
    assert len(response.content) > 1000


def test_export_docx_success_and_contains_edited_content() -> None:
    payload = _sample_brief_payload("Edited Clinic Portal")
    response = client.post(
        "/api/requests/req-export-001/export/docx",
        json=payload,
    )
    assert response.status_code == 200
    assert (
        response.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert "Edited_Clinic_Portal_Project_Brief.docx" in response.headers[
        "content-disposition"
    ]

    doc = Document(BytesIO(response.content))
    all_text = "\n".join(p.text for p in doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                all_text += "\n" + cell.text

    assert "Edited Clinic Portal" in all_text
    assert "Payment Integration" in all_text
    assert "Which payment gateway do you prefer?" in all_text
    assert "To be confirmed" in all_text


def test_export_invalid_brief_rejected() -> None:
    response = client.post("/api/requests/req-export-001/export/pdf", json={})
    assert response.status_code == 422
