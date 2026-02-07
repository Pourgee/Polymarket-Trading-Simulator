"""Gamma API client with caching."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

from polymarket_sim.config import Config
from polymarket_sim.exceptions import PolymarketAPIError

logger = logging.getLogger(__name__)


@dataclass
class _CacheEntry:
    value: Any
    expires_at: float


class GammaClient:
    """Gamma API client with TTL cache and pagination."""

    def __init__(
        self,
        config: Optional[Config] = None,
        client: Optional[httpx.AsyncClient] = None,
        ttl_seconds: int = 300,
        time_fn: Any = time.monotonic,
    ) -> None:
        self.config = config or Config()
        self.base_url = self.config.api.gamma_url
        self._client = client or httpx.AsyncClient(base_url=self.base_url, timeout=30)
        self._ttl = ttl_seconds
        self._time_fn = time_fn
        self._cache: Dict[str, _CacheEntry] = {}

    async def close(self) -> None:
        await self._client.aclose()

    def _cache_get(self, key: str) -> Optional[Any]:
        entry = self._cache.get(key)
        if not entry:
            return None
        if entry.expires_at < self._time_fn():
            self._cache.pop(key, None)
            return None
        return entry.value

    def _cache_set(self, key: str, value: Any) -> None:
        self._cache[key] = _CacheEntry(value=value, expires_at=self._time_fn() + self._ttl)

    async def _request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        try:
            response = await self._client.get(endpoint, params=params)
        except httpx.RequestError as exc:
            raise PolymarketAPIError(0, str(exc), endpoint) from exc

        logger.info(
            "api_call",
            extra={"method": "GET", "endpoint": endpoint, "status": response.status_code},
        )

        if response.status_code >= 400:
            raise PolymarketAPIError(response.status_code, response.text, endpoint)
        return response.json()

    async def search_markets(self, query: str) -> List[Dict[str, Any]]:
        return await self._request("/search", params={"q": query})

    async def get_active_markets(self, tag: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"active": "true", "closed": "false", "limit": limit, "offset": offset}
        if tag:
            params["tag"] = tag
        return await self._request("/markets", params=params)

    async def get_events(self) -> List[Dict[str, Any]]:
        return await self._request("/events")

    async def fetch_all_markets(self, tag: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        cache_key = f"markets:{tag or 'all'}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached

        results: List[Dict[str, Any]] = []
        offset = 0
        while True:
            batch = await self.get_active_markets(tag=tag, limit=limit, offset=offset)
            results.extend(batch)
            if len(batch) < limit:
                break
            offset += limit
            await asyncio.sleep(0)

        self._cache_set(cache_key, results)
        return results
