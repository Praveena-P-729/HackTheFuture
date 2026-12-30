"""Tests for authentication, role selection (owner/viewer), JWT, and Google Sign-In."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import init_db
from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_auth.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-unit-tests-123456789")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    get_settings.cache_clear()
    init_db(str(db_file))
    with TestClient(app) as tc:
        yield tc
    get_settings.cache_clear()


def test_register_login_and_me_flow(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Praveena Owner",
            "email": "owner@example.com",
            "password": "StrongPassword123",
            "role": "owner",
        },
    )
    assert reg.status_code == 201, reg.text
    body = reg.json()["data"]
    assert body["user"]["email"] == "owner@example.com"
    assert body["user"]["role"] == "owner"
    assert "password_hash" not in body["user"]
    token = body["access_token"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Duplicate",
            "email": "owner@example.com",
            "password": "AnotherPassword1",
            "role": "viewer",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = client.post(
        "/api/auth/login",
        json={"email": "owner@example.com", "password": "StrongPassword123"},
    )
    assert good_login.status_code == 200

    # /me with valid token succeeds
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["data"]["role"] == "owner"

    # /me with tampered token rejected
    tampered = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}x"})
    assert tampered.status_code == 401

    # /me without token rejected
    assert client.get("/api/auth/me").status_code == 401


def test_role_enforcement_with_module18_test_cases(client: TestClient):
    owner_token = client.post(
        "/api/auth/register",
        json={
            "full_name": "Owner User",
            "email": "owner2@example.com",
            "password": "Password123!",
            "role": "owner",
        },
    ).json()["data"]["access_token"]

    viewer_token = client.post(
        "/api/auth/register",
        json={
            "full_name": "Viewer User",
            "email": "viewer2@example.com",
            "password": "Password123!",
            "role": "viewer",
        },
    ).json()["data"]["access_token"]

    brief_res = client.post(
        "/api/briefs",
        json={
            "brief": {
                "request_id": "req-auth-role-test",
                "original_request": "Simple web app for task tracking.",
                "project_title": {"value": "Task App", "source": "client_provided"},
                "project_type": "Web App",
                "project_overview": "Task tracking.",
                "main_objective": "Track tasks",
                "intended_outcome": "Clarity",
                "sections": {},
            }
        },
    )
    brief_id = brief_res.json()["data"]["id"]

    # Owner CAN create test cases
    ok = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "title": "Owner Creates Test Case",
            "steps": ["Open app"],
            "expected_result": "Works",
        },
    )
    assert ok.status_code == 201

    # Viewer CANNOT create test cases even if spoofing X-User-Role: owner
    blocked = client.post(
        f"/api/briefs/{brief_id}/test-cases",
        headers={
            "Authorization": f"Bearer {viewer_token}",
            "X-User-Role": "owner",
        },
        json={
            "title": "Viewer Spoof Attempt",
            "steps": ["Open app"],
            "expected_result": "Must fail",
        },
    )
    assert blocked.status_code == 403

    # Viewer CAN read test cases
    read_ok = client.get(
        f"/api/briefs/{brief_id}/test-cases",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert read_ok.status_code == 200
    assert len(read_ok.json()["data"]) == 1


def test_google_auth_unconfigured_returns_503(client: TestClient):
    cfg = client.get("/api/auth/config").json()["data"]
    assert cfg["google_enabled"] is False

    res = client.post(
        "/api/auth/google",
        json={"id_token": "x" * 40, "role": "viewer"},
    )
    assert res.status_code == 503


def test_google_auth_verified_token_creates_and_signs_in_user(client: TestClient, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")
    get_settings.cache_clear()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "aud": "test-client-id.apps.googleusercontent.com",
        "email": "googleuser@example.com",
        "email_verified": "true",
        "name": "Google User",
        "sub": "google-sub-123",
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.return_value = mock_resp

    with patch("app.services.auth_service.httpx.Client", return_value=mock_client):
        res = client.post(
            "/api/auth/google",
            json={"id_token": "valid-mock-google-id-token-123456", "role": "viewer"},
        )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["user"]["email"] == "googleuser@example.com"
    assert data["user"]["role"] == "viewer"
    assert data["user"]["auth_provider"] == "google"
    assert data["access_token"]


def test_firebase_google_auth_unconfigured_returns_503(client: TestClient, monkeypatch):
    monkeypatch.setenv("FIREBASE_WEB_API_KEY", "")
    get_settings.cache_clear()
    cfg = client.get("/api/auth/config").json()["data"]
    assert cfg["firebase_google_enabled"] is False

    res = client.post(
        "/api/auth/firebase-google",
        json={"id_token": "x" * 40, "role": "owner"},
    )
    assert res.status_code == 503


def test_firebase_google_auth_verified_token_creates_user(client: TestClient, monkeypatch):
    monkeypatch.setenv("FIREBASE_WEB_API_KEY", "AIzaMockFirebaseWebKey123456")
    get_settings.cache_clear()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "users": [
            {
                "localId": "fb-uid-999",
                "email": "fbuser@example.com",
                "emailVerified": True,
                "displayName": "Firebase Google User",
            }
        ]
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_resp

    with patch("app.services.auth_service.httpx.Client", return_value=mock_client):
        res = client.post(
            "/api/auth/firebase-google",
            json={"id_token": "valid-mock-firebase-id-token-123456", "role": "owner"},
        )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert data["user"]["email"] == "fbuser@example.com"
    assert data["user"]["role"] == "owner"
    assert data["user"]["auth_provider"] == "google"
    assert data["access_token"]
