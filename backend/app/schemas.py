"""
Pydantic schemas: the shape of data going IN to and OUT of the API.

Why separate from models.py?
- models.py describes the DATABASE (includes hashed_password).
- schemas.py describes the API (what a client may send / is allowed to see).
Keeping them apart means we can never accidentally send hashed_password to a
client: UserRead simply has no such field.
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Body of POST /auth/register."""

    # EmailStr checks the format ("abc" is rejected with a 422 error automatically).
    email: EmailStr
    # Field(...) adds validation rules. Too short = weak; the upper limit stops
    # someone sending a 10 MB "password" to slow down hashing.
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """What the API returns about a user. Note: no password field at all."""

    # from_attributes=True lets Pydantic read from a SQLAlchemy User object
    # (user.id, user.email ...) instead of only from dicts.
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    """Body returned by POST /auth/login."""

    access_token: str
    # "bearer" is the standard name: the client must send the header
    # "Authorization: Bearer <token>" on later requests.
    token_type: str = "bearer"
