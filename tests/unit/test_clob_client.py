import asyncio
from typing import Any, Dict, List

import httpx
import pytest

from polymarket_sim.data.collectors.clob_client import ClobClient
from polymarket_sim.data.collectors.rate_limiter import RateLimiter
from polymarket_sim.exceptions import RateLimitError


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept: List[float] = []

    def time(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds
        await asyncio.sleep(0)


def _make_client(handler) -> ClobClient:
    transport = httpx.MockTransport(handler)
    client = httpx.AsyncClient(transport=transport, base_url="https://clob.polymarket.com")
    return ClobClient(client=client, rate_limit_per_minute=100, rate_limit_capacity=1)


@pytest.mark.asyncio
async def test_get_price_success():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"price": 0.55})

    client = _make_client(handler)
    data = await client.get_price("token")
    assert data["price"] == 0.55
    await client.close()


@pytest.mark.asyncio
async def test_rate_limit_backoff_and_retry(monkeypatch):
    calls: List[int] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(429, text="too many")
        return httpx.Response(200, json={"ok": True})

    async def fake_sleep(_: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    client = _make_client(handler)
    data = await client.get_markets()
    assert data["ok"] is True
    assert len(calls) == 3
    await client.close()


@pytest.mark.asyncio
async def test_rate_limit_exhausted(monkeypatch):
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="too many")

    async def fake_sleep(_: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    client = _make_client(handler)
    with pytest.raises(RateLimitError):
        await client.get_markets()
    await client.close()


@pytest.mark.asyncio
async def test_rate_limiter_timing():
    start = asyncio.get_running_loop().time()
    limiter = RateLimiter(rate_per_minute=100, capacity=1)

    for _ in range(5):
        await limiter.acquire()

    elapsed = asyncio.get_running_loop().time() - start
    assert elapsed >= 3.0
