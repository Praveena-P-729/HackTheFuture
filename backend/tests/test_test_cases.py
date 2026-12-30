"""Comprehensive tests for Module 18: Requirement-to-Test Case Generator."""

import csv
import io
import sqlite3
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.ai.analyzer import (
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    InvalidAIResponseError,
)
from app.db import init_db
from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Isolated SQLite database per test."""
    db_file = tmp_path / "test_mod18.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    from app.config import get_settings

    get_settings.cache_clear()
    init_db(str(db_file))
    with TestClient(app) as tc:
        yield tc
    get_settings.cache_clear()


def _make_brief_payload(
    request_id: str = "req-mod18-001",
    title: str = "Clinic Portal",
    confirmed_reqs=None,
    unclear_reqs=None,
    criteria=None,
):
    if confirmed_reqs is None:
        confirmed_reqs = [
            {
                "id": "REQ-1",
                "title": "Patient Appointment Booking",
                "description": "Patients can login and submit appointment booking form with maximum 200 characters note.",
                "status": "confirmed",
                "evidence": "patients can book appointments online",
                "source": "client_provided",
            },
            {
                "id": "REQ-2",
                "title": "Billing Module (Out of Scope)",
                "description": "Excluded from phase 1 release.",
                "status": "confirmed",
                "evidence": "out of scope",
                "source": "client_provided",
            },
            {
                "id": "REQ-3",
                "title": "Fast Mobile UX",
                "description": "Portal should feel modern and fast.",
                "status": "confirmed",
                "evidence": "fast, easy to use on mobile",
                "source": "client_provided",
            },
        ]
    if unclear_reqs is None:
        unclear_reqs = [
            {
                "id": "REQ-4",
                "title": "SMS Reminder Channel",
                "description": "Reminder channel not confirmed yet.",
                "status": "unclear",
                "evidence": "",
                "source": "ai_suggested",
            }
        ]
    if criteria is None:
        criteria = [
            {
                "id": "AC-1",
                "title": "Appointment Booking Confirmation",
                "description": "Patients can submit valid booking and receive confirmation.",
                "status": "confirmed",
                "evidence": "book appointments",
                "source": "client_provided",
            },
            {
                "id": "AC-2",
                "title": "Doctor Daily Schedule",
                "description": "Doctors can view daily schedule.",
                "status": "confirmed",
                "evidence": "view their daily schedule",
                "source": "client_provided",
            },
        ]

    return {
        "brief": {
            "request_id": request_id,
            "original_request": "Clinic portal where patients can book appointments online and doctors can view their daily schedule. Billing is out of scope.",
            "project_title": {"value": title, "source": "client_provided"},
            "project_type": "Web Application",
            "project_overview": "Clinic portal for appointments.",
            "main_objective": "Online booking",
            "intended_outcome": "Reduced phone scheduling",
            "sections": {
                "confirmed_requirements": confirmed_reqs,
                "unclear_requirements": unclear_reqs,
                "missing_requirements": [],
                "functional_requirements": [],
                "non_functional_requirements": [],
                "design_requirements": [],
                "technical_requirements": [],
                "user_roles": [],
                "timeline": {},
                "budget": {},
                "deliverables": [],
                "constraints": [],
                "acceptance_criteria": criteria,
                "clarification_questions": [],
            },
            "generation_status": "completed",
        },
        "user_modified": False,
        "generation_status": "completed",
    }


def _create_brief(client: TestClient, request_id: str = "req-mod18-001", **kwargs) -> str:
    res = client.post("/api/briefs", json=_make_brief_payload(request_id=request_id, **kwargs))
    assert res.status_code in (200, 201), res.text
    return res.json()["data"]["id"]


def test_rule_based_generation_skips_excluded_and_unclear_and_flags_open_questions(client: TestClient):
    brief_id = _create_brief(client)
    res = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based"},
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["created_count"] > 0

    # REQ-2 (out of scope) and REQ-4 (unclear) must be skipped with reasons
    skipped_ids = {s["requirement_id"] for s in data["skipped_requirements"]}
    assert "REQ-2" in skipped_ids
    assert "REQ-4" in skipped_ids

    # No test cases generated for excluded or unclear requirements
    linked_ids = {tc["linked_requirement_id"] for tc in data["created_test_cases"]}
    assert "REQ-2" not in linked_ids
    assert "REQ-4" not in linked_ids
    assert "REQ-1" in linked_ids

    # REQ-1 has input + limit (200 characters) + role (patient/login) cues
    req1_types = {
        tc["case_type"] for tc in data["created_test_cases"] if tc["linked_requirement_id"] == "REQ-1"
    }
    assert {"positive", "negative", "boundary", "permission"}.issubset(req1_types)

    # REQ-3 has ambiguous terms ('modern', 'fast') and no matched criterion -> open questions flagged
    assert len(data["open_questions"]) >= 1
    assert any("REQ-3" == q["linked_requirement_id"] for q in data["open_questions"])


def test_duplicate_prevention_on_repeated_generation(client: TestClient):
    brief_id = _create_brief(client)
    first = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based"},
    ).json()["data"]
    assert first["created_count"] > 0

    second = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based", "regenerate": False},
    ).json()["data"]
    assert second["created_count"] == 0
    assert second["skipped_duplicate_count"] == first["created_count"]


def test_manual_edit_and_approved_preservation_with_proposals(client: TestClient):
    brief_id = _create_brief(client)
    gen = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based", "requirement_ids": ["REQ-1"]},
    ).json()["data"]
    tc = gen["created_test_cases"][0]

    # Manually edit & approve the test case
    edited = client.put(
        f"/api/briefs/{brief_id}/test-cases/{tc['id']}",
        json={"notes": "Custom manual QA note", "review_status": "Approved"},
    )
    assert edited.status_code == 200
    assert edited.json()["data"]["is_manual_edit"] is True
    assert edited.json()["data"]["review_status"] == "Approved"

    # Regenerate must NOT overwrite manual edits/approved case — must emit proposal
    regen = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based", "requirement_ids": ["REQ-1"], "regenerate": True},
    ).json()["data"]
    assert regen["proposed_changes_count"] >= 1

    # Verify original case is untouched
    after_regen = client.get(f"/api/briefs/{brief_id}/test-cases/{tc['id']}").json()["data"]
    assert after_regen["notes"] == "Custom manual QA note"
    assert after_regen["review_status"] == "Approved"

    # Reject proposal leaves original intact
    proposal_id = regen["proposals"][0]["id"]
    dec = client.post(
        f"/api/briefs/{brief_id}/test-cases/proposals/{proposal_id}",
        json={"decision": "reject"},
    )
    assert dec.status_code == 200
    assert dec.json()["data"]["status"] == "rejected"


def test_stale_marking_on_requirement_change_and_removal(client: TestClient):
    brief_id = _create_brief(client)
    gen = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based", "requirement_ids": ["REQ-1"]},
    ).json()["data"]
    tc_id = gen["created_test_cases"][0]["id"]

    # Update brief: modify REQ-1 description -> test case must become Needs Update (not deleted)
    updated_payload = _make_brief_payload(
        confirmed_reqs=[
            {
                "id": "REQ-1",
                "title": "Patient Appointment Booking",
                "description": "Patients can login and book appointments with maximum 500 characters note and insurance ID.",
                "status": "confirmed",
                "evidence": "patients can book appointments online",
                "source": "client_provided",
            }
        ]
    )
    put_res = client.put(f"/api/briefs/{brief_id}", json=updated_payload)
    assert put_res.status_code == 200

    tc_after = client.get(f"/api/briefs/{brief_id}/test-cases/{tc_id}").json()["data"]
    assert tc_after["review_status"] == "Needs Update"
    assert "changed" in tc_after["is_stale_reason"].lower()

    # Verify brief_version bumped
    meta = client.get(f"/api/briefs/{brief_id}/test-cases/meta").json()["data"]
    assert meta["brief_version"] == 2


def test_ids_never_reused_after_delete(client: TestClient):
    brief_id = _create_brief(client)
    c1 = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        json={
            "title": "First Manual Test Case",
            "steps": ["Open app", "Check page"],
            "expected_result": "Page renders cleanly",
        },
    ).json()["data"]
    assert c1["test_case_code"] == "TC-001"

    del_res = client.delete(f"/api/briefs/{brief_id}/test-cases/{c1['id']}")
    assert del_res.status_code == 200

    c2 = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        json={
            "title": "Second Manual Test Case",
            "steps": ["Open app", "Check again"],
            "expected_result": "Page renders cleanly",
        },
    ).json()["data"]
    assert c2["test_case_code"] == "TC-002"


def test_permissions_enforced_on_reads_and_writes(client: TestClient):
    brief_id = _create_brief(client)
    other_id = _create_brief(client, request_id="req-mod18-002", title="Other Project")

    # Cross-project scope header rejected with 403
    r_cross = client.get(
        f"/api/briefs/{brief_id}/test-cases",
        headers={"X-Project-Scope": other_id},
    )
    assert r_cross.status_code == 403

    # Read-only role cannot write
    r_write = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        headers={"X-User-Role": "viewer"},
        json={
            "title": "Blocked Case",
            "steps": ["Step 1"],
            "expected_result": "Should fail",
        },
    )
    assert r_write.status_code == 403

    # Nonexistent brief returns 404
    assert client.get("/api/briefs/missing-id/test-cases").status_code == 404


def test_ai_generation_errors_do_not_damage_existing_data(client: TestClient):
    brief_id = _create_brief(client)
    seeded = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        json={
            "title": "Existing Safe Case",
            "steps": ["Step 1"],
            "expected_result": "Must remain intact",
        },
    ).json()["data"]

    for exc, expected_code in [
        (AIProviderUnavailableError("down"), 503),
        (AIProviderTimeoutError("timeout"), 504),
        (InvalidAIResponseError("bad schema"), 502),
    ]:
        with patch("app.ai.test_case_generator.call_llm_json", side_effect=exc):
            res = client.post(
                f"/api/briefs/{brief_id}/test-cases/generate",
                json={"mode": "ai"},
            )
            assert res.status_code == expected_code

    existing = client.get(f"/api/briefs/{brief_id}/test-cases").json()["data"]
    assert len(existing) == 1
    assert existing[0]["id"] == seeded["id"]


def test_ai_partial_failure_rejects_unconfirmed_requirement_links(client: TestClient):
    brief_id = _create_brief(client)
    fake_ai = {
        "test_cases": [
            {
                "title": "Valid AI Case",
                "linked_requirement_id": "REQ-1",
                "linked_requirement_title": "Patient Appointment Booking",
                "linked_criterion_id": "AC-1",
                "linked_criterion_text": "Appointment Booking Confirmation",
                "case_type": "positive",
                "priority": "high",
                "steps": ["Open booking form", "Submit valid data"],
                "expected_result": "Confirmation displayed",
            },
            {
                "title": "Illegal Excluded Case",
                "linked_requirement_id": "REQ-2",
                "linked_requirement_title": "Billing Module (Out of Scope)",
                "case_type": "positive",
                "priority": "low",
                "steps": ["Open billing"],
                "expected_result": "Should be rejected",
            },
        ],
        "open_questions": [],
    }
    with patch("app.ai.test_case_generator.call_llm_json", return_value=fake_ai):
        res = client.post(
            f"/api/briefs/{brief_id}/test-cases/generate",
            json={"mode": "ai"},
        )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["created_count"] == 1
    assert len(data["partial_failures"]) == 1
    assert "REQ-2" in data["partial_failures"][0]


def test_csv_export_neutralizes_formula_injection(client: TestClient):
    brief_id = _create_brief(client)
    client.post(
        f"/api/briefs/{brief_id}/test-cases",
        json={
            "title": "=CMD|' /C calc'!A0",
            "steps": ["+SUM(1,1)", "@evil"],
            "expected_result": "-dangerous",
            "notes": "=1+1",
        },
    )
    res = client.get(f"/api/briefs/{brief_id}/test-cases/export/csv")
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]

    content = res.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(content)))
    assert len(rows) == 2
    data_row = rows[1]
    assert data_row[1].startswith("'=")
    assert data_row[13].startswith("'-")
    assert data_row[18].startswith("'=")


def test_bulk_review_search_filter_coverage_and_traceability(client: TestClient):
    brief_id = _create_brief(client)
    gen = client.post(
        f"/api/briefs/{brief_id}/test-cases/generate",
        json={"mode": "rule_based"},
    ).json()["data"]
    ids = [tc["id"] for tc in gen["created_test_cases"][:2]]

    bulk = client.post(
        f"/api/briefs/{brief_id}/test-cases/bulk-review",
        json={"test_case_ids": ids, "review_status": "Approved"},
    )
    assert bulk.status_code == 200
    assert bulk.json()["updated_count"] == 2

    approved = client.get(
        f"/api/briefs/{brief_id}/test-cases",
        params={"review_status": "Approved"},
    ).json()["data"]
    assert len(approved) == 2

    cov = client.get(f"/api/briefs/{brief_id}/test-cases/coverage").json()["data"]
    assert cov["total_criteria"] == 2
    assert cov["covered_criteria"] == 1
    assert cov["uncovered_criteria"] == 1
    assert cov["by_review_status"]["Approved"] == 2

    trace = client.get(f"/api/briefs/{brief_id}/test-cases/traceability").json()["data"]
    assert len(trace) >= 3


def test_safe_idempotent_migration_on_legacy_schema(tmp_path):
    db_file = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db_file))
    conn.execute(
        """
        CREATE TABLE project_briefs (
            id TEXT PRIMARY KEY,
            request_id TEXT NOT NULL UNIQUE,
            project_title TEXT NOT NULL,
            project_type TEXT NOT NULL DEFAULT '',
            original_request TEXT NOT NULL,
            project_overview TEXT NOT NULL,
            structured_brief TEXT NOT NULL,
            generation_status TEXT NOT NULL DEFAULT 'completed',
            user_modified INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

    # Running init_db twice must add brief_version safely and be idempotent.
    init_db(str(db_file))
    init_db(str(db_file))

    conn = sqlite3.connect(str(db_file))
    cols = {r[1] for r in conn.execute("PRAGMA table_info(project_briefs)").fetchall()}
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    conn.close()

    assert "brief_version" in cols
    assert {"test_case_counters", "test_cases", "test_case_open_questions", "test_case_proposals"}.issubset(tables)
