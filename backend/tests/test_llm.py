"""
Tests for LLMClient's validation and retry logic, with a fake OpenAI client.

The fake mimics only the tiny part of the openai library we use:
client.chat.completions.create(...) -> response.choices[0].message.content
SimpleNamespace builds simple objects with those attributes.
"""
from types import SimpleNamespace

import pytest

from app.llm import LLMClient, LLMError

VALID_JSON = """{
  "job_title": "Working Student AI", "company": "Siemens Energy",
  "location": "Erlangen", "working_hours": "20 hours/week",
  "languages": ["English"], "required_skills": ["Python"],
  "nice_to_have_skills": []
}"""


class FakeOpenAI:
    """Returns the given replies one after another and records each request."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        content = self.replies.pop(0)
        message = SimpleNamespace(content=content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def make_client(replies):
    fake = FakeOpenAI(replies)
    return LLMClient(api_key="x", base_url="x", model="test-model", client=fake), fake


def test_valid_reply_is_parsed():
    llm, fake = make_client([VALID_JSON])
    result = llm.extract_requirements("posting text")
    assert result.company == "Siemens Energy"
    assert len(fake.requests) == 1
    # We really asked for strict structured output:
    assert fake.requests[0]["response_format"]["json_schema"]["strict"] is True


def test_invalid_reply_is_retried_once():
    llm, fake = make_client(['{"job_title": "missing fields"}', VALID_JSON])
    result = llm.extract_requirements("posting text")
    assert result.required_skills == ["Python"]
    assert len(fake.requests) == 2


def test_two_invalid_replies_raise_llm_error():
    llm, _ = make_client(["not json", "still not json"])
    with pytest.raises(LLMError):
        llm.extract_requirements("posting text")


def test_extra_fields_are_rejected():
    # extra="forbid": a field we didn't ask for means the output is untrustworthy
    bad = VALID_JSON.replace('"nice_to_have_skills": []', '"nice_to_have_skills": [], "salary": "1M"')
    llm, _ = make_client([bad, bad])
    with pytest.raises(LLMError):
        llm.extract_requirements("posting text")
