"""
Tests for the health endpoints.

TestClient sends real HTTP requests to the app in memory, so no server and
no Docker are needed. Run with:  pytest   (from the backend/ folder)
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.fixture
def sqlite_db():
    """Replace PostgreSQL with an in-memory SQLite DB for one test.

    app.dependency_overrides tells FastAPI: "whenever an endpoint asks for
    get_db, use this function instead". After the test we remove the override
    so other tests are not affected.
    """
    engine = create_engine("sqlite:///:memory:")
    TestSession = sessionmaker(bind=engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def test_health_db_when_database_reachable(sqlite_db):
    response = client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "reachable"}


def test_health_db_when_database_down():
    """Point at a port where nothing listens, to check we return 503, not a crash."""
    bad_engine = create_engine(
        "postgresql+psycopg://x:x@localhost:1/x", connect_args={"connect_timeout": 1}
    )
    BadSession = sessionmaker(bind=bad_engine)

    def broken_get_db():
        db = BadSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = broken_get_db
    try:
        response = client.get("/health/db")
        assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()
