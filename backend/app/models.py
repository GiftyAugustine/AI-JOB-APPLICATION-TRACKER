"""
Database tables, written as Python classes (the "M" in ORM = Object-Relational Mapping).

Each class = one table. Each attribute = one column.
SQLAlchemy turns `User(email="a@b.de")` into an INSERT, and query results back
into User objects, so we rarely write SQL by hand.
"""
import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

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

    # relationship = a Python-level link, NOT a column. user.applications gives
    # a list of this user's Application objects. cascade="all, delete-orphan":
    # deleting a user through the ORM also deletes their applications.
    applications: Mapped[list["Application"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ApplicationStatus(str, enum.Enum):
    """The stages of a job application.

    Inheriting from str makes each member behave like a plain string
    ("applied"), so it turns into JSON and database text without extra work.
    """

    saved = "saved"          # found it, not applied yet
    applied = "applied"
    interview = "interview"
    offer = "offer"
    rejected = "rejected"


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)

    # ForeignKey: user_id must match an existing users.id, the database
    # enforces this. ondelete="CASCADE": if a user row is deleted directly in
    # the database, their applications are deleted too (no orphan rows).
    # index=True: we filter by user_id in EVERY query, so it must be fast.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    company: Mapped[str] = mapped_column(String(200))
    role_title: Mapped[str] = mapped_column(String(200))

    # Mapped[str | None] = this column may be empty (NULL in SQL).
    job_url: Mapped[str | None] = mapped_column(String(500))

    # native_enum=False stores the status as plain text (VARCHAR) instead of a
    # PostgreSQL ENUM type. Why: adding a new status later (e.g. "withdrawn")
    # then needs no database change. Pydantic checks the allowed values instead.
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus, native_enum=False, length=20),
        default=ApplicationStatus.saved,
        server_default="saved",
    )

    applied_date: Mapped[date | None] = mapped_column(Date)  # date only, no time
    notes: Mapped[str | None] = mapped_column(Text)          # Text = no length limit

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # onupdate=func.now(): SQLAlchemy sets a new time whenever the row is updated.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # The other side of User.applications: application.user gives the owner.
    user: Mapped[User] = relationship(back_populates="applications")
