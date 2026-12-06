"""
Database tables, written as Python classes (the "M" in ORM = Object-Relational Mapping).

Each class = one table. Each attribute = one column.
SQLAlchemy turns `User(email="a@b.de")` into an INSERT, and query results back
into User objects, so we rarely write SQL by hand.

Milestone 3 will add the Application table here.
"""
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class User(Base):
    __tablename__ = "users"

    # Mapped[int] = the Python type; mapped_column(...) = the database details.
    # primary_key=True: unique ID, PostgreSQL fills it automatically (1, 2, 3 ...).
    id: Mapped[int] = mapped_column(primary_key=True)

    # unique=True: the database itself refuses two users with the same email,
    # even if our Python check were ever skipped. index=True: fast lookups by
    # email, which we do on every login.
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    # We NEVER store the password itself, only a one-way hash of it (see security.py).
    hashed_password: Mapped[str] = mapped_column(String(255))

    # server_default=func.now(): the DATABASE sets the time when the row is
    # inserted. timezone=True stores it with a time zone, avoiding confusion
    # between your laptop (Berlin) and a cloud server (UTC).
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
