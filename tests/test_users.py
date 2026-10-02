from datetime import timedelta

from app.auth import create_access_token
from tests.helpers import API, get_auth_headers, login_user, register_user


def test_register_user(client):
    response = register_user(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "test@example.com"
    assert body["name"] == "Test User"
    assert body["is_active"] is True
    assert "id" in body and "created_at" in body
    assert "password" not in body
    assert "hashed_password" not in body


def test_duplicate_registration_is_rejected(client):
    assert register_user(client).status_code == 201
    assert register_user(client).status_code == 409
    # Email comparison ignores upper/lower case.
    assert register_user(client, email="TEST@example.com").status_code == 409


def test_invalid_registration_returns_422_without_echoing_password(client):
    response = register_user(client, password="pw-1234")  # only 7 characters
    assert response.status_code == 422
    assert "pw-1234" not in response.text
    assert register_user(client, email="not-an-email").status_code == 422


def test_login_success(client):
    register_user(client)
    response = login_user(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_with_wrong_password_or_unknown_email(client):
    register_user(client)
    assert login_user(client, password="wrong-password").status_code == 401
    assert login_user(client, email="nobody@example.com").status_code == 401


def test_me_returns_logged_in_user(client, auth_headers):
    response = client.get(f"{API}/users/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "test@example.com"
    assert "hashed_password" not in body


def test_me_requires_authentication(client):
    assert client.get(f"{API}/users/me").status_code == 401


def test_me_rejects_invalid_and_expired_tokens(client):
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get(f"{API}/users/me", headers=bad).status_code == 401

    register_user(client)
    expired_token = create_access_token(1, expires_delta=timedelta(minutes=-1))
    expired = {"Authorization": f"Bearer {expired_token}"}
    assert client.get(f"{API}/users/me", headers=expired).status_code == 401
