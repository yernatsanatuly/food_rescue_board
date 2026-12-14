from fastapi.testclient import TestClient


def test_register_success(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Tester",
            "password": "SecurePassword123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["full_name"] == "Alice Tester"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    duplicate = client.post(
        "/api/auth/register",
        json={
            "email": "ALICE@example.com",
            "full_name": "Alice Duplicate",
            "password": "SecurePassword123!",
        },
    )
    assert duplicate.status_code == 409


def test_login_success_and_wrong_password_rejected(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "bob@example.com",
            "full_name": "Bob Tester",
            "password": "BobPassword123!",
        },
    )
    assert reg.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "bob@example.com",
            "password": "BobPassword123!",
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "bob@example.com"

    bad_login = client.post(
        "/api/auth/login",
        json={
            "email": "bob@example.com",
            "password": "WrongPassword!",
        },
    )
    assert bad_login.status_code == 401


def test_protected_requests_rejected_without_valid_auth(client: TestClient, future_deadline: str) -> None:
    no_auth_me = client.get("/api/auth/me")
    assert no_auth_me.status_code == 401

    bad_token_me = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_token_me.status_code == 401

    no_auth_create = client.post(
        "/api/offers",
        json={
            "title": "Unauthorized Offer",
            "description": "Should not be created without JWT.",
            "category": "Meal",
            "pickup_location": "Main Hall",
            "total_portions": 3,
            "pickup_deadline": future_deadline,
        },
    )
    assert no_auth_create.status_code == 401
