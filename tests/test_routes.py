from datetime import datetime, timezone

import pytest

from app.services.eta_service import DEFAULT_AVERAGE_SPEED_KMH, calculate_eta, haversine_km
from tests.helpers import API


def test_train_route_is_ordered(client):
    response = client.get(f"{API}/routes/train/1")
    assert response.status_code == 200
    body = response.json()
    stops = body["stops"]
    assert body["train_id"] == 1
    assert body["total_stops"] == len(stops)
    assert [s["station_order"] for s in stops] == list(range(1, len(stops) + 1))
    assert stops[0]["station_code"] == "CSMT"
    assert stops[0]["scheduled_arrival"] is None
    assert stops[0]["scheduled_departure"] is not None
    assert stops[-1]["station_name"] == "Kalyan"
    assert stops[-1]["scheduled_departure"] is None


def test_train_route_not_found(client):
    assert client.get(f"{API}/routes/train/99999").status_code == 404


def test_live_location(client):
    response = client.get(f"{API}/routes/live/1")
    assert response.status_code == 200
    body = response.json()
    assert body["train_id"] == 1
    assert body["current_station"] == "Dadar"
    assert body["next_station"] == "Kurla"
    assert body["speed"] == 45.0
    assert 18.0 < body["latitude"] < 20.0
    assert 72.0 < body["longitude"] < 74.0
    assert "last_updated" in body
    # The data must be clearly marked as demo data.
    assert body["is_demo"] is True
    assert body["data_source"] == "demo"
    assert "DEMO" in body["notice"]


def test_live_location_not_found(client):
    assert client.get(f"{API}/routes/live/99999").status_code == 404


def test_next_station(client):
    response = client.get(f"{API}/routes/live/1/next-station")
    assert response.status_code == 200
    body = response.json()
    assert body["current_station"] == "Dadar"
    assert body["next_station"] == "Kurla"
    assert body["next_station_code"] == "KRL"
    assert client.get(f"{API}/routes/live/99999/next-station").status_code == 404


def test_eta_is_marked_as_demo_and_unofficial(client):
    response = client.get(f"{API}/routes/live/1/eta")
    assert response.status_code == 200
    body = response.json()
    assert body["next_station"] == "Kurla"
    assert body["distance_km"] > 0
    assert body["eta_minutes"] > 0
    assert body["is_demo"] is True
    assert "NOT an official railway ETA" in body["notice"]
    assert "DEMO" in body["notice"]
    assert client.get(f"{API}/routes/live/99999/eta").status_code == 404


def test_eta_uses_default_speed_for_a_halted_train(client):
    # Train 7 (Virar - Churchgate) is "Scheduled" and standing at its first station.
    body = client.get(f"{API}/routes/live/7/eta").json()
    assert body["speed_used_kmh"] == DEFAULT_AVERAGE_SPEED_KMH


def test_haversine_distance():
    assert haversine_km(19.0, 72.8, 19.0, 72.8) == 0
    # One degree of latitude is about 111 km.
    assert haversine_km(19.0, 72.8, 20.0, 72.8) == pytest.approx(111.19, rel=0.01)


def test_calculate_eta():
    now = datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc)
    result = calculate_eta(19.0, 72.8, 19.1, 72.8, speed_kmh=60.0, now=now)
    assert result.eta_minutes == pytest.approx(11.1, abs=0.2)
    assert result.estimated_arrival > now

    stopped = calculate_eta(19.0, 72.8, 19.1, 72.8, speed_kmh=0.0, now=now)
    assert stopped.speed_used_kmh == DEFAULT_AVERAGE_SPEED_KMH
