"""Tests for Module 09 project brief storage, history, search, filter, sort, pagination, and export."""

import time

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import init_db
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Use a fresh temporary SQLite DB for every test."""
    db_file = tmp_path / "test_app.db"
    settings = get_settings()
    monkeypatch.setattr(settings, "database_path", str(db_file))
    init_db(str(db_file))
    yield


def _make_payload(
    request_id: str,
    title: str,
    overview: str = "E-commerce storefront overview.",
    original_request: str = "I need an e-commerce website with login.",
    status: str = "completed",
    user_modified: bool = False,
) -> dict:
    return {
        "brief": {
            "request_id": request_id,
            "original_request": original_request,
            "project_title": {"value": title, "source": "ai_suggested"},
            "project_type": "Web Application",
            "project_overview": overview,
            "main_objective": "Deliver a clear solution.",
            "intended_outcome": "Successful launch.",
            "sections": {
                "confirmed_requirements": [
                    {
                        "id": "req-c-1",
                        "title": "User Login",
                        "description": "Allow sign-in.",
                        "status": "confirmed",
                        "evidence": "login",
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
                "clarification_questions": [],
            },
            "generation_status": status,
        },
        "user_modified": user_modified,
        "generation_status": status,
    }


def test_empty_history() -> None:
    response = client.get("/api/briefs")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["items"] == []
    assert data["total"] == 0
    assert data["total_pages"] == 1


def test_save_dedupe_retrieve_update_delete_flow() -> None:
    # 1. Create
    create_res = client.post("/api/briefs", json=_make_payload("r-1", "Clinic Portal"))
    assert create_res.status_code == 201
    created = create_res.json()["data"]
    brief_id = created["id"]
    created_at = created["created_at"]
    updated_at_initial = created["updated_at"]

    # 2. Saving again with same request_id must NOT duplicate
    dup_res = client.post("/api/briefs", json=_make_payload("r-1", "Clinic Portal v2"))
    assert dup_res.status_code == 200
    assert dup_res.json()["data"]["id"] == brief_id
    assert client.get("/api/briefs").json()["data"]["total"] == 1

    # 3. Get single brief
    get_res = client.get(f"/api/briefs/{brief_id}")
    assert get_res.status_code == 200
    assert get_res.json()["data"]["project_title"] == "Clinic Portal v2"

    # 4. Update brief and verify updated_at advances
    time.sleep(0.02)
    update_res = client.put(
        f"/api/briefs/{brief_id}",
        json=_make_payload("r-1", "Clinic Portal Final", user_modified=True),
    )
    assert update_res.status_code == 200
    updated = update_res.json()["data"]
    assert updated["project_title"] == "Clinic Portal Final"
    assert updated["user_modified"] is True
    assert updated["created_at"] == created_at
    assert updated["updated_at"] >= updated_at_initial

    # 5. Export saved brief as PDF and DOCX using Module 8 endpoints
    saved_brief = updated["structured_brief"]
    pdf_res = client.post("/api/requests/r-1/export/pdf", json=saved_brief)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    docx_res = client.post("/api/requests/r-1/export/docx", json=saved_brief)
    assert docx_res.status_code == 200
    assert (
        docx_res.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

    # 6. Delete brief
    del_res = client.delete(f"/api/briefs/{brief_id}")
    assert del_res.status_code == 204
    assert client.get(f"/api/briefs/{brief_id}").status_code == 404


def test_search_filter_sort_and_pagination() -> None:
    client.post(
        "/api/briefs",
        json=_make_payload("r-a", "Zebra Store", overview="Retail shop", status="completed"),
    )
    time.sleep(0.01)
    client.post(
        "/api/briefs",
        json=_make_payload(
            "r-b",
            "Alpha App",
            overview="Fitness tracker",
            original_request="Need a mobile workout app with login.",
            status="draft",
        ),
    )
    time.sleep(0.01)
    client.post(
        "/api/briefs",
        json=_make_payload("r-c", "Beta Portal", overview="Client CRM", status="completed"),
    )

    # Search by title (case-insensitive)
    s_title = client.get("/api/briefs?search=  ZEBRA ").json()["data"]
    assert s_title["total"] == 1
    assert s_title["items"][0]["project_title"] == "Zebra Store"

    # Search by overview
    s_desc = client.get("/api/briefs?search=fitness").json()["data"]
    assert s_desc["total"] == 1
    assert s_desc["items"][0]["project_title"] == "Alpha App"

    # Search by original_request
    s_orig = client.get("/api/briefs?search=workout").json()["data"]
    assert s_orig["total"] == 1
    assert s_orig["items"][0]["project_title"] == "Alpha App"

    # Filter by status
    f_draft = client.get("/api/briefs?status=draft").json()["data"]
    assert f_draft["total"] == 1
    assert f_draft["items"][0]["project_title"] == "Alpha App"

    # Sort alphabetical
    sorted_alpha = client.get("/api/briefs?sort=alphabetical").json()["data"]["items"]
    assert [i["project_title"] for i in sorted_alpha] == [
        "Alpha App",
        "Beta Portal",
        "Zebra Store",
    ]

    # Pagination
    p1 = client.get("/api/briefs?sort=alphabetical&page=1&page_size=2").json()["data"]
    assert len(p1["items"]) == 2
    assert p1["total"] == 3
    assert p1["total_pages"] == 2

    p2 = client.get("/api/briefs?sort=alphabetical&page=2&page_size=2").json()["data"]
    assert len(p2["items"]) == 1
    assert p2["items"][0]["project_title"] == "Zebra Store"


def test_nonexistent_brief_returns_404() -> None:
    assert client.get("/api/briefs/does-not-exist").status_code == 404
    assert client.delete("/api/briefs/does-not-exist").status_code == 404
    assert (
        client.put(
            "/api/briefs/does-not-exist",
            json=_make_payload("r-x", "Missing"),
        ).status_code
        == 404
    )
