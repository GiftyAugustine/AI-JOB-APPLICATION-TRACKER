"""Tests for the rate limiter, using a fake clock (no real waiting)."""
from app.main import app
from app.rate_limit import RateLimiter, analyze_limiter
from app.routers.postings import get_llm
from tests.test_applications import make_user
from tests.test_postings import POSTING, FakeLLM


class FakeClock:
    """A clock we move forward by hand."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):  # makes the object callable like a function: clock()
        return self.now


def test_allows_up_to_max_calls_then_blocks():
    limiter = RateLimiter(max_calls=2, period_seconds=60, clock=FakeClock())
    assert limiter.allow("user1") is True
    assert limiter.allow("user1") is True
    assert limiter.allow("user1") is False


def test_window_slides():
    clock = FakeClock()
    limiter = RateLimiter(max_calls=1, period_seconds=60, clock=clock)
    assert limiter.allow("user1") is True
    clock.now = 59
    assert limiter.allow("user1") is False  # still inside the window
    clock.now = 60
    assert limiter.allow("user1") is True   # first call has left the window


def test_users_are_counted_separately():
    limiter = RateLimiter(max_calls=1, period_seconds=60, clock=FakeClock())
    assert limiter.allow("user1") is True
    assert limiter.allow("user2") is True


def test_analyze_endpoint_returns_429_over_limit(client):
    app.dependency_overrides[get_llm] = lambda: FakeLLM()
    headers = make_user(client, "a@uni-passau.de")
    original = analyze_limiter.max_calls
    analyze_limiter.max_calls = 2
    try:
        codes = [
            client.post("/postings/analyze", json={"text": POSTING}, headers=headers).status_code
            for _ in range(3)
        ]
    finally:
        analyze_limiter.max_calls = original
    assert codes == [200, 200, 429]
