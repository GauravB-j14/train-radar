"""Shared test setup.

The environment variables MUST be set before the app is imported, so the tests
use their own temporary database and never touch train_radar.db.
"""

import os
import tempfile

_TEST_DB_DIR = tempfile.mkdtemp(prefix="train_radar_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_DIR}/test_train_radar.db"
os.environ["SECRET_KEY"] = "test-secret-key-used-only-by-the-automated-tests"
os.environ["PASSWORD_HASH_ITERATIONS"] = "1000"  # fast hashing for tests
os.environ["SEED_DEMO_DATA"] = "true"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402,F401  (registers the tables)
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

from tests.helpers import get_auth_headers  # noqa: E402


@pytest.fixture()
def client():
    """A fresh, seeded database and a running app for every test."""
    Base.metadata.drop_all(bind=engine)
    # Using TestClient as a context manager runs the app's startup code
    # (create tables + seed demo data).
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client):
    """Headers of a registered and logged-in user."""
    return get_auth_headers(client)
