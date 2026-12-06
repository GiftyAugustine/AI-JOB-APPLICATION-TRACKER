"""
A simple rate limiter: at most N calls per user per time window.

WHY: on a public URL anyone can register and call /postings/analyze, and every
call uses our LLM quota. Without a limit, one person (or a script) could use
up the whole free tier in minutes.

ALGORITHM ("sliding window log"): for each user we remember the times of
their recent calls. On a new call we first forget calls older than the window,
then allow the call only if fewer than max_calls remain.

LIMITATION (good to mention in an interview): the data lives in this process's
memory. It resets when the server restarts, and with several server instances
each would count separately. A production system would store the counts in
Redis instead. For one small free instance this is enough.
"""
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from app.config import get_settings


class RateLimiter:
    def __init__(
        self,
        max_calls: int,
        period_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        # clock is a parameter so tests can use a fake clock instead of waiting
        # an hour. time.monotonic never jumps backwards (unlike the wall clock).
        self.clock = clock
        # deque = a list that is fast to remove items from the FRONT
        self._calls: dict[str, deque[float]] = defaultdict(deque)
        # FastAPI runs `def` endpoints in several threads at once. The lock
        # makes sure two requests can't update the same list at the same time.
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = self.clock()
        with self._lock:
            calls = self._calls[key]
            while calls and now - calls[0] >= self.period_seconds:
                calls.popleft()  # forget calls outside the window
            if len(calls) >= self.max_calls:
                return False
            calls.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._calls.clear()


# One shared limiter for the analyze endpoint
analyze_limiter = RateLimiter(
    max_calls=get_settings().analyze_limit_per_hour, period_seconds=3600
)
