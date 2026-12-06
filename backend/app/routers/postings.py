"""
The AI feature: paste a job posting, get structured requirements + a skill match.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.deps import get_current_user
from app.llm import LLMClient, LLMError, build_llm_client
from app.models import User, UserSkill
from app.rate_limit import analyze_limiter
from app.schemas import PostingAnalysis, PostingInput
from app.skills import compute_match

router = APIRouter(prefix="/postings", tags=["postings"])

# A logger named after this module ("app.routers.postings"), so log lines show
# where they came from.
logger = logging.getLogger(__name__)


def get_llm(settings: Settings = Depends(get_settings)) -> LLMClient:
    """Dependency that provides the LLM client.

    Being a dependency means tests can swap it for a fake (no real API calls,
    no key needed, no cost). Getting settings through Depends(get_settings)
    lets tests swap the settings too.
    """
    if not settings.llm_api_key:
        # 503: the server works, but this feature isn't configured
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI analysis is not configured (LLM_API_KEY is missing)",
        )
    return build_llm_client(settings)


def enforce_analyze_limit(user: User = Depends(get_current_user)) -> None:
    """Stop the request with 429 Too Many Requests if this user hit the limit."""
    if not analyze_limiter.allow(str(user.id)):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many analyses in the last hour. Please try again later.",
        )


@router.post(
    "/analyze",
    response_model=PostingAnalysis,
    responses={
        429: {"description": "Hourly analysis limit reached"},
        502: {"description": "The LLM failed or returned invalid data"},
        503: {"description": "AI analysis is not configured"},
    },
)
def analyze_posting(
    posting: PostingInput,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    # Checked BEFORE the LLM client is created: no quota is touched if over the limit
    _limit: None = Depends(enforce_analyze_limit),
    llm: LLMClient = Depends(get_llm),
) -> PostingAnalysis:
    # This is a normal `def`, not `async def`: the LLM call blocks while it
    # waits for the answer. FastAPI runs `def` endpoints in a thread pool, so
    # other requests are still served meanwhile.
    try:
        requirements = llm.extract_requirements(posting.text)
    except LLMError as error:
        # The user gets a friendly message; the DEVELOPER gets the real reason
        # in the server logs. Never show internal error details to users.
        logger.warning(
            "Posting analysis failed for user %s (posting length %d): %s | cause: %r",
            user.id, len(posting.text), error, error.__cause__,
        )
        # 502 Bad Gateway: OUR server is fine, the service behind it failed.
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            detail="Could not analyse the posting right now. Please try again.",
        )

    user_skills = db.scalars(select(UserSkill.name).where(UserSkill.user_id == user.id)).all()
    match = compute_match(
        requirements.required_skills, requirements.nice_to_have_skills, user_skills
    )
    return PostingAnalysis(requirements=requirements, match=match)
