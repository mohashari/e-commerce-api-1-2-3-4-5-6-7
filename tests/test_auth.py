"""Authentication and user profile endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_and_fetch_profile(client: TestClient) -> None:
    """Registering a new user returns a Bearer token and grants access to /me."""
    reg_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.shopper@example.com",
            "full_name": "New Shopper",
            "password": "StrongPassword123!",
        },
    )
    assert reg_response.status_code == 201
    data = reg_response.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "new.shopper@example.com"
    assert data["user"]["is_admin"] is False

    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["full_name"] == "New Shopper"


def test_duplicate_registration_rejected(client: TestClient) -> None:
    """Registering with an already-used email returns 409 Conflict."""
    payload = {
        "email": "duplicate@example.com",
        "full_name": "First User",
        "password": "Password123!",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


def test_login_invalid_credentials_rejected(client: TestClient) -> None:
    """Incorrect password returns 401 Unauthorized."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "customer@pyshop.dev", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_me_requires_authentication(client: TestClient) -> None:
    """Unauthenticated request to /api/v1/auth/me returns 401."""
    assert client.get("/api/v1/auth/me").status_code == 401
