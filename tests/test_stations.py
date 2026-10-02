from tests.helpers import API


def test_station_listing(client):
    response = client.get(f"{API}/stations")
    assert response.status_code == 200
    stations = response.json()
    assert len(stations) >= 13
    codes = {station["code"] for station in stations}
    assert {"CSMT", "DR", "KRL", "TNA", "KYN"} <= codes


def test_station_search(client):
    response = client.get(f"{API}/stations", params={"search": "dad"})
    assert [s["name"] for s in response.json()] == ["Dadar"]


def test_station_by_id_and_code(client):
    by_code = client.get(f"{API}/stations/code/krl")  # lower case works too
    assert by_code.status_code == 200
    station = by_code.json()
    assert station["name"] == "Kurla"

    by_id = client.get(f"{API}/stations/{station['id']}")
    assert by_id.status_code == 200
    assert by_id.json() == station


def test_station_not_found(client):
    assert client.get(f"{API}/stations/99999").status_code == 404
    assert client.get(f"{API}/stations/code/NOPE").status_code == 404
