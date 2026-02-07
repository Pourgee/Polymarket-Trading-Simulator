import httpx
import pytest

from polymarket_sim.data.collectors.gamma_client import GammaClient


def _make_client(handler, ttl=300, time_fn=None) -> GammaClient:
    transport = httpx.MockTransport(handler)
    client = httpx.AsyncClient(transport=transport, base_url="https://gamma-api.polymarket.com")
    return GammaClient(client=client, ttl_seconds=ttl, time_fn=time_fn)


@pytest.mark.asyncio
async def test_fetch_all_markets_paginates_and_caches():
    calls = {"count": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        offset = int(params.get("offset", 0))
        limit = int(params.get("limit", 100))
        calls["count"] += 1
        if offset >= 200:
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[{"id": offset + i} for i in range(limit)])

    t = {"now": 0.0}

    def time_fn() -> float:
        return t["now"]

    client = _make_client(handler, ttl=300, time_fn=time_fn)
    results = await client.fetch_all_markets()
    assert len(results) == 200
    # cached
    results2 = await client.fetch_all_markets()
    assert len(results2) == 200
    assert calls["count"] == 3  # two pages plus empty page
    await client.close()


@pytest.mark.asyncio
async def test_cache_expires():
    calls = {"count": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(200, json=[{"id": 1}])

    t = {"now": 0.0}

    def time_fn() -> float:
        return t["now"]

    client = _make_client(handler, ttl=1, time_fn=time_fn)
    await client.fetch_all_markets()
    t["now"] = 2.0
    await client.fetch_all_markets()
    assert calls["count"] == 2
    await client.close()
