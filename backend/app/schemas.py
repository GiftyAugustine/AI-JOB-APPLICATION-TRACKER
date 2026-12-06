"""
Pydantic schemas: the shape of data going IN to and OUT of the API.

Why separate from models.py?
- models.py describes the DATABASE (includes hashed_password, user_id).
- schemas.py describes the API (what a client may send / is allowed to see).
Keeping them apart means we can never accidentally send hashed_password to a
client: UserRead simply has no such field.
"""
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

from app.models import ApplicationStatus

# ======================= Users =======================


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


# ======================= Applications =======================
# Pattern: a Base class with the shared fields, then small classes for each use.
# This avoids writing the same fields (and rules) three times.


class ApplicationBase(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    role_title: str = Field(min_length=1, max_length=200)
    job_url: str | None = Field(default=None, max_length=500)
    # Only the five ApplicationStatus values are accepted; anything else = 422.
    status: ApplicationStatus = ApplicationStatus.saved
    applied_date: date | None = None  # format "2026-12-06"
    notes: str | None = Field(default=None, max_length=5000)


class ApplicationCreate(ApplicationBase):
    """Body of POST /applications. Same fields as the base.

    Note what is NOT here: user_id. The owner always comes from the login
    token, never from the request body, so nobody can create data for
    another user.
    """


class ApplicationUpdate(BaseModel):
    """Body of PATCH /applications/{id}. Every field is optional.

    PATCH = partial update: the client sends only what changed, e.g.
    {"status": "interview"}. (PUT would mean "replace the whole object".)
    """

    company: str | None = Field(default=None, min_length=1, max_length=200)
    role_title: str | None = Field(default=None, min_length=1, max_length=200)
    job_url: str | None = Field(default=None, max_length=500)
    status: ApplicationStatus | None = None
    applied_date: date | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def required_fields_cannot_be_null(self) -> "ApplicationUpdate":
        """Optional means "you may leave it out", NOT "you may set it to null".

        {"company": null} would try to store NULL in a NOT NULL column and crash
        with a 500 error. model_fields_set = the fields the client actually sent.
        Raising ValueError here makes FastAPI answer 422 with a clear message.
        (job_url, applied_date and notes MAY be null: that's how you clear them.)
        """
        for field in ("company", "role_title", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ApplicationRead(ApplicationBase):
    """What the API returns: the base fields + the ones the server creates."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class ApplicationStats(BaseModel):
    """Counts for the dashboard, e.g. {"total": 7, "by_status": {"applied": 4, ...}}."""

    total: int
    by_status: dict[ApplicationStatus, int]


# ======================= Skills profile =======================

# A reusable type: a string, whitespace stripped, 1-100 characters.
SkillName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SkillsUpdate(BaseModel):
    """Body of PUT /profile/skills: the COMPLETE new list (PUT = replace)."""

    skills: list[SkillName] = Field(max_length=200)


class SkillsRead(BaseModel):
    skills: list[str]


# ======================= Job posting analysis =======================


class JobRequirements(BaseModel):
    """What the LLM must return. This class is ALSO the JSON schema we send
    to the LLM (JobRequirements.model_json_schema()), so the schema and the
    validation can never drift apart.

    Rules for the LLM provider's "strict" mode:
    - every field is required (no defaults below) -> unknown text = ""
    - no extra fields allowed (extra="forbid" -> additionalProperties: false)
    """

    model_config = ConfigDict(extra="forbid")

    job_title: str = Field(description="Job title as written in the posting")
    company: str = Field(description="Company name, or empty string if not stated")
    location: str = Field(description="City/country and remote/hybrid info, or empty string")
    working_hours: str = Field(description="e.g. '20 hours/week', 'full-time', or empty string")
    languages: list[str] = Field(
        description="Human languages required, with level if stated, e.g. 'German (B2)'"
    )
    required_skills: list[str] = Field(
        description="Technical skills/tools that are required or must-have"
    )
    nice_to_have_skills: list[str] = Field(
        description="Technical skills/tools described as a plus, nice to have, or preferred"
    )


class PostingInput(BaseModel):
    """Body of POST /postings/analyze."""

    # min_length: catches empty or accidental pastes.
    # max_length: limits cost; every character is sent to the paid/limited LLM.
    text: str = Field(min_length=50, max_length=20000)


class SkillMatch(BaseModel):
    # None when the posting lists no skills at all (a score would be meaningless)
    score: int | None = Field(description="0-100, required skills count double")
    matched_required: list[str]
    missing_required: list[str]
    matched_nice_to_have: list[str]
    missing_nice_to_have: list[str]


class PostingAnalysis(BaseModel):
    requirements: JobRequirements
    match: SkillMatch
