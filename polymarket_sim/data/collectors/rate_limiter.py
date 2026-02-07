"""Async token-bucket rate limiter."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable


@dataclass
class RateLimiter:
    """Token bucket rate limiter for async contexts."""

    rate_per_minute: int
    capacity: int | None = None
    time_fn: Callable[[], float] = time.monotonic
    sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep

    def __post_init__(self) -> None:
        if self.rate_per_minute <= 0:
            raise ValueError("rate_per_minute must be positive")
        self.capacity = self.capacity or self.rate_per_minute
        self._tokens = 0.0
        self._last_refill = self.time_fn()

    async def acquire(self) -> None:
        while True:
            now = self.time_fn()
            elapsed = max(0.0, now - self._last_refill)
            refill_rate = self.rate_per_minute / 60.0
            self._tokens = min(self.capacity, self._tokens + elapsed * refill_rate)
            self._last_refill = now

            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return

            needed = 1.0 - self._tokens
            sleep_for = needed / refill_rate if refill_rate > 0 else 1.0
            await self.sleep_fn(sleep_for)
