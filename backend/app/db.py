"""
Database connection setup with SQLAlchemy 2.

Three pieces:
- engine:       manages a pool of connections to PostgreSQL
- SessionLocal: a factory that creates Session objects (one unit of work)
- get_db():     a FastAPI dependency that gives each request its own session
                and always closes it afterwards
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# create_engine does NOT connect yet; it connects the first time a query runs.
# pool_pre_ping=True checks a connection is still alive before using it, which
# avoids errors when the database restarted or a cloud DB closed idle connections.
engine = create_engine(get_settings().database_url, pool_pre_ping=True)

# autoflush=False: nothing is sent to the DB until we say so (more predictable).
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Parent class for all our table models (User, Application, ... in Milestone 2)."""


def get_db() -> Generator[Session, None, None]:
    # "yield" makes this a generator: FastAPI runs the code before yield,
    # hands the session to the endpoint, then runs the "finally" part after the
    # response, even if the endpoint raised an error. No leaked connections.
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
