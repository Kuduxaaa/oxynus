"""
Request pacing and rate measurement.

A `TokenBucket` with a capacity of one token releases requests evenly at
its rate, with no burst: the first request goes at once, each later one
waits `1 / rate` seconds after the previous. Every attack has its own
bucket at its configured rate, and every request also takes a token from
the workstation's global bucket (`GLOBAL_RATE`), so several attacks
together never exceed the global cap. `RateMeter` measures the rate
actually achieved over a sliding window, for progress events.
"""

import asyncio
import time

from collections import deque
from typing import Deque


class TokenBucket:
    """
    Even pacing at a fixed rate.

    Attributes:
        rate: Tokens per second.
    """

    def __init__(self, rate: float):
        self.rate = rate
        self._tokens = 1.0
        self._stamp = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """
        Wait for a token and take it. Waiters are served in order.
        """

        async with self._lock:
            while True:
                now = time.monotonic()
                self._tokens = min(1.0, self._tokens + (now - self._stamp) * self.rate)
                self._stamp = now

                if self._tokens >= 1.0:
                    self._tokens -= 1.0

                    return

                await asyncio.sleep((1.0 - self._tokens) / self.rate)


class RateMeter:
    """
    Events per second over a sliding window.
    """

    def __init__(self, window: float):
        self._window = window
        self._stamps: Deque[float] = deque()

    def add(self, count: int = 1) -> None:
        """
        Record events now.
        """

        now = time.monotonic()

        for _ in range(count):
            self._stamps.append(now)

        self._trim(now)

    def rate(self) -> float:
        """
        Events per second over the window, one decimal.
        """

        now = time.monotonic()
        self._trim(now)

        return round(len(self._stamps) / self._window, 1)

    def _trim(self, now: float) -> None:
        """
        Forget events older than the window.
        """

        while self._stamps and now - self._stamps[0] > self._window:
            self._stamps.popleft()
