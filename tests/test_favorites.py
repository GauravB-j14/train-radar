from tests.helpers import API, get_auth_headers


def test_favorites_require_authentication(client):
    assert client.get(f"{API}/favorites").status_code == 401
    assert client.post(f"{API}/favorites/1").status_code == 401
    assert client.delete(f"{API}/favorites/1").status_code == 401


def test_favorites_start_empty(client, auth_headers):
    response = client.get(f"{API}/favorites", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_add_and_list_favorite(client, auth_headers):
    response = client.post(f"{API}/favorites/1", headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["train_id"] == 1
    assert body["train"]["train_number"] == "90101"

    favorites = client.get(f"{API}/favorites", headers=auth_headers).json()
    assert [f["train_id"] for f in favorites] == [1]


def test_duplicate_favorite_is_rejected(client, auth_headers):
    assert client.post(f"{API}/favorites/1", headers=auth_headers).status_code == 201
    assert client.post(f"{API}/favorites/1", headers=auth_headers).status_code == 409


def test_favorite_for_unknown_train_is_404(client, auth_headers):
    assert client.post(f"{API}/favorites/99999", headers=auth_headers).status_code == 404


def test_remove_favorite(client, auth_headers):
    client.post(f"{API}/favorites/1", headers=auth_headers)
    assert client.delete(f"{API}/favorites/1", headers=auth_headers).status_code == 204
    assert client.get(f"{API}/favorites", headers=auth_headers).json() == []
    # Removing it again -> not found.
    assert client.delete(f"{API}/favorites/1", headers=auth_headers).status_code == 404


def test_users_only_see_their_own_favorites(client, auth_headers):
    client.post(f"{API}/favorites/1", headers=auth_headers)

    other_headers = get_auth_headers(client, email="other@example.com")
    assert client.get(f"{API}/favorites", headers=other_headers).json() == []
    # The other user can favorite the same train independently.
    assert client.post(f"{API}/favorites/1", headers=other_headers).status_code == 201
