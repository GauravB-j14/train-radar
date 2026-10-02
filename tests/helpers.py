"""Small helper functions used by several test files."""

API = "/api/v1"
TEST_PASSWORD = "password123"


def register_user(client, email="test@example.com", name="Test User", password=TEST_PASSWORD):
    return client.post(
        f"{API}/users/register",
        json={"name": name, "email": email, "password": password},
    )


def login_user(client, email="test@example.com", password=TEST_PASSWORD):
    # OAuth2 login uses form data with the fields "username" and "password".
    return client.post(f"{API}/users/login", data={"username": email, "password": password})


def get_auth_headers(client, email="test@example.com") -> dict[str, str]:
    """Register + log in a user and return the Authorization header."""
    register_user(client, email=email)
    token = login_user(client, email=email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
