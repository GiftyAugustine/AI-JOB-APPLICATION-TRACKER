"""
Shared test setup. pytest loads conftest.py automatically; fixtures defined
here can be used by any test just by naming them as a parameter.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers the tables on Base.metadata)
from app.db import Base, get_db
from app.main import app
from app.rate_limit import analyze_limiter


@pytest.fixture
def client():
    """A TestClient backed by a fresh, empty in-memory SQLite database.

    Every test that uses `client` starts with no users, so tests can't affect
    each other.
    """
    engine = create_engine(
        "sqlite://",  # in-memory database
        # TestClient runs the app in another thread; SQLite normally forbids
        # sharing a connection across threads.
        connect_args={"check_same_thread": False},
        # An in-memory SQLite DB lives inside ONE connection. StaticPool makes
        # every session reuse that same connection, so they all see the tables.
        poolclass=StaticPool,
    )
    # Create tables straight from models.py (fine for tests; the real database
    # uses Alembic migrations instead).
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    analyze_limiter.reset()  # every test starts with no recorded calls
    with TestClient(app) as test_client:
        yield test_client  # the test runs here
    # Clean-up after the test
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
