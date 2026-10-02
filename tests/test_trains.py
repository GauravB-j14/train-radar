import math

from tests.helpers import API


def test_train_listing_has_pagination_fields(client):
    response = client.get(f"{API}/trains", params={"page": 1, "limit": 20})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "page", "limit", "total", "pages"}
    assert body["page"] == 1 and body["limit"] == 20
    assert body["total"] >= 5
    assert len(body["items"]) == body["total"]  # all trains fit on one page


def test_train_listing_pagination(client):
    total = client.get(f"{API}/trains").json()["total"]
    response = client.get(f"{API}/trains", params={"page": 2, "limit": 3})
    body = response.json()
    assert len(body["items"]) == 3
    assert body["pages"] == math.ceil(total / 3)

    ids_page_1 = [t["id"] for t in client.get(f"{API}/trains", params={"page": 1, "limit": 3}).json()["items"]]
    ids_page_2 = [t["id"] for t in body["items"]]
    assert not set(ids_page_1) & set(ids_page_2)


def test_train_listing_rejects_bad_pagination(client):
    assert client.get(f"{API}/trains", params={"page": 0}).status_code == 422
    assert client.get(f"{API}/trains", params={"limit": 1000}).status_code == 422


def test_train_listing_filters(client):
    fast = client.get(f"{API}/trains", params={"train_type": "fast"}).json()
    assert fast["total"] >= 1
    assert all(t["train_type"] == "Fast" for t in fast["items"])

    delayed = client.get(f"{API}/trains", params={"status": "Delayed"}).json()
    assert delayed["total"] >= 1
    assert all(t["status"] == "Delayed" for t in delayed["items"])

    searched = client.get(f"{API}/trains", params={"search": "Virar"}).json()
    assert searched["total"] >= 1
    assert all("Virar" in t["train_name"] for t in searched["items"])


def test_train_details_include_ordered_stops(client):
    response = client.get(f"{API}/trains/1")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 1
    assert body["source"] == "CSMT"
    assert body["total_stops"] == len(body["stops"])
    assert body["stops"][0]["station_order"] == 1


def test_train_details_not_found(client):
    response = client.get(f"{API}/trains/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Train not found"


def test_train_by_number(client):
    response = client.get(f"{API}/trains/number/90101")
    assert response.status_code == 200
    assert response.json()["train_number"] == "90101"
    assert client.get(f"{API}/trains/number/00000").status_code == 404


def test_train_search_by_name_and_number(client):
    by_name = client.get(f"{API}/trains/search", params={"q": "CSMT"})
    assert by_name.status_code == 200
    assert len(by_name.json()) >= 1
    assert all("CSMT" in t["train_name"] for t in by_name.json())

    by_number = client.get(f"{API}/trains/search", params={"q": "90501"})
    assert [t["train_number"] for t in by_number.json()] == ["90501"]

    assert client.get(f"{API}/trains/search", params={"q": "zzzz-no-match"}).json() == []


def test_train_search_rejects_blank_query(client):
    assert client.get(f"{API}/trains/search", params={"q": ""}).status_code == 422
    assert client.get(f"{API}/trains/search", params={"q": "   "}).status_code == 400


def test_delay_prediction_is_not_implemented(client):
    response = client.get(f"{API}/trains/1/delay-prediction")
    assert response.status_code == 501
    assert "not implemented" in response.json()["detail"].lower()
    assert client.get(f"{API}/trains/99999/delay-prediction").status_code == 404
