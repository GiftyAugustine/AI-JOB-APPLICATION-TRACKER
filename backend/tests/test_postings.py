"""
Tests for POST /postings/analyze, using a FAKE LLM.

Why fake it? Tests must be fast, free, repeatable and work offline (and in
CI on GitHub, where there is no API key). The real LLM is tested separately
by the evaluation set (Milestone 5). Here we test OUR code around it.
"""
import pytest

from app.config import Settings, get_settings
from app.llm import LLMError
from app.main import app
from app.routers.postings import get_llm
from app.schemas import JobRequirements
from tests.test_applications import make_user

POSTING = "We are looking for a working student. " * 3  # just needs to pass min_length

FAKE_REQUIREMENTS = JobRequirements(
    job_title="Working Student AI",
    company="Siemens Energy",
    location="Erlangen, hybrid",
    working_hours="20 hours/week",
    languages=["English (C1)"],
    required_skills=["Python", "LLMs", "Docker"],
    nice_to_have_skills=["Azure"],
)


class FakeLLM:
    """Has the same method as the real LLMClient, so the endpoint can't tell
    the difference. This is called "duck typing"."""

    def __init__(self, result=FAKE_REQUIREMENTS, error=None):
        self.result = result
        self.error = error

    def extract_requirements(self, posting_text):
        if self.error:
            raise self.error
        return self.result


@pytest.fixture
def use_llm():
    """Lets a test choose which fake LLM the endpoint gets."""

    def _use(fake):
        app.dependency_overrides[get_llm] = lambda: fake

    return _use


def test_analyze_returns_requirements_and_match(client, use_llm):
    use_llm(FakeLLM())
    headers = make_user(client, "a@uni-passau.de")
    client.put("/profile/skills", json={"skills": ["python", "docker"]}, headers=headers)

    response = client.post("/postings/analyze", json={"text": POSTING}, headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["requirements"]["company"] == "Siemens Energy"
    assert body["match"]["matched_required"] == ["Python", "Docker"]
    assert body["match"]["missing_required"] == ["LLMs"]
    # (2*2 + 0) / (2*3 + 1) = 4/7 = 57%
    assert body["match"]["score"] == 57


def test_analyze_llm_failure_returns_502(client, use_llm):
    use_llm(FakeLLM(error=LLMError("boom")))
    headers = make_user(client, "a@uni-passau.de")
    response = client.post("/postings/analyze", json={"text": POSTING}, headers=headers)
    assert response.status_code == 502


def test_analyze_without_api_key_returns_503(client):
    # Real get_llm, but with settings that have no key. Values passed
    # directly to Settings(...) win over environment variables.
    app.dependency_overrides[get_settings] = lambda: Settings(llm_api_key="")
    headers = make_user(client, "a@uni-passau.de")
    response = client.post("/postings/analyze", json={"text": POSTING}, headers=headers)
    assert response.status_code == 503


def test_analyze_rejects_too_short_text(client, use_llm):
    use_llm(FakeLLM())
    headers = make_user(client, "a@uni-passau.de")
    response = client.post("/postings/analyze", json={"text": "too short"}, headers=headers)
    assert response.status_code == 422


def test_analyze_requires_login(client, use_llm):
    use_llm(FakeLLM())
    assert client.post("/postings/analyze", json={"text": POSTING}).status_code == 401
