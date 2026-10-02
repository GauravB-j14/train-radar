from sqlalchemy import func, select

from app.database import SessionLocal, engine
from app.models import LiveTrainLocation, Station, Train
from app.seed.seed_data import seed_demo_data

API = "/api/v1"


def test_health_endpoint(client):
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "Train Radar API"}


def test_application_starts_and_docs_work(client):
    assert client.get("/").status_code == 200
    assert "DEMO" in client.get("/").json()["notice"]
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_tests_use_a_separate_database():
    assert "train_radar_tests_" in str(engine.url)


def test_demo_data_is_seeded_on_startup(client):
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Station)) >= 13
        train_count = db.scalar(select(func.count()).select_from(Train))
        assert train_count >= 5
        # Every train has live-location information.
        assert db.scalar(select(func.count()).select_from(LiveTrainLocation)) == train_count


def test_seeding_twice_does_not_duplicate_data(client):
    with SessionLocal() as db:
        assert seed_demo_data(db) is False
