"""Tests for the POST /api/requests/analyze endpoint."""

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.request import MAX_REQUEST_LENGTH

client = TestClient(app)


def test_valid_project_request() -> None:
    payload = {
        "project_request": "  I need a modern e-commerce website with user login and payment integration.  "
    }
    response = client.post("/api/requests/analyze", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Project request received successfully"
    assert body["data"]["original_request"] == (
        "I need a modern e-commerce website with user login and payment integration."
    )
    assert body["data"]["status"] == "received"
    assert isinstance(body["data"]["request_id"], str)
    assert len(body["data"]["request_id"]) > 0


def test_empty_request_rejected() -> None:
    response = client.post("/api/requests/analyze", json={"project_request": ""})
    assert response.status_code == 422


def test_whitespace_only_request_rejected() -> None:
    response = client.post("/api/requests/analyze", json={"project_request": "   \n\t  "})
    assert response.status_code == 422


def test_request_exceeding_max_length_rejected() -> None:
    oversized = "a" * (MAX_REQUEST_LENGTH + 1)
    response = client.post(
        "/api/requests/analyze", json={"project_request": oversized}
    )
    assert response.status_code == 422


def test_missing_project_request_field_rejected() -> None:
    response = client.post("/api/requests/analyze", json={})
    assert response.status_code == 422


def test_invalid_data_type_rejected() -> None:
    response = client.post("/api/requests/analyze", json={"project_request": 12345})
    assert response.status_code == 422


def test_unique_request_id_generation() -> None:
    payload = {"project_request": "Build an inventory management dashboard."}
    first = client.post("/api/requests/analyze", json=payload)
    second = client.post("/api/requests/analyze", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["data"]["request_id"] != second.json()["data"]["request_id"]
