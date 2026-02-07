"""Async wrapper around Polymarket CLOB API."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from polymarket_sim.config import Config
from polymarket_sim.data.collectors.rate_limiter import RateLimiter
from polymarket_sim.exceptions import (
    AuthenticationError,
    MarketNotFoundError,
    PolymarketAPIError,
    RateLimitError,
)

logger = logging.getLogger(__name__)


class ClobClient:
    """CLOB REST API client with rate limiting and retries."""

    def __init__(
        self,
        config: Optional[Config] = None,
        client: Optional[httpx.AsyncClient] = None,
        rate_limit_per_minute: Optional[int] = None,
        rate_limit_capacity: int = 1,
        time_fn: Any = time.monotonic,
    ) -> None:
        self.config = config or Config()
        self.base_url = self.config.api.clob_url
        self._client = client or httpx.AsyncClient(base_url=self.base_url, timeout=30)
        limit = rate_limit_per_minute or self.config.rate_limits.general_per_minute
        self._limiter = RateLimiter(rate_per_minute=limit, capacity=rate_limit_capacity, time_fn=time_fn)
        self._time_fn = time_fn

    async def close(self) -> None:
        await self._client.aclose()

    async def _request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        await self._limiter.acquire()
        url = endpoint
        retries = 3
        backoff = self.config.rate_limits.backoff_seconds.initial
        max_backoff = self.config.rate_limits.backoff_seconds.max

        for attempt in range(retries + 1):
            start = self._time_fn()
            try:
                response = await self._client.request(method, url, params=params)
            except httpx.RequestError as exc:
                if attempt >= retries:
                    raise PolymarketAPIError(0, str(exc), endpoint) from exc
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, max_backoff)
                continue

            latency = self._time_fn() - start
            logger.info(
                "api_call",
                extra={"method": method, "endpoint": endpoint, "status": response.status_code, "latency": latency},
            )

            if response.status_code == 429:
                if attempt >= retries:
                    raise RateLimitError(429, response.text, endpoint)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, max_backoff)
                continue

            if response.status_code in (401, 403):
                raise AuthenticationError(response.status_code, response.text, endpoint)
            if response.status_code == 404:
                raise MarketNotFoundError(404, response.text, endpoint)
            if response.status_code >= 500:
                if attempt >= retries:
                    raise PolymarketAPIError(response.status_code, response.text, endpoint)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, max_backoff)
                continue

            response.raise_for_status()
            return response.json()

        raise PolymarketAPIError(500, "Max retries exceeded", endpoint)

    async def get_markets(self) -> List[Dict[str, Any]]:
        return await self._request("GET", "/markets")

    async def get_market(self, condition_id: str) -> Dict[str, Any]:
        return await self._request("GET", f"/markets/{condition_id}")

    async def get_order_book(self, token_id: str) -> Dict[str, Any]:
        return await self._request("GET", "/book", params={"token_id": token_id})

    async def get_price(self, token_id: str) -> Dict[str, Any]:
        return await self._request("GET", "/price", params={"token_id": token_id})

    async def get_midpoint(self, token_id: str) -> Dict[str, Any]:
        return await self._request("GET", "/midpoint", params={"token_id": token_id})

    async def get_price_history(self, market_id: str, fidelity: str, interval: str = "max") -> Dict[str, Any]:
        return await self._request(
            "GET",
            "/prices-history",
            params={"market": market_id, "fidelity": fidelity, "interval": interval},
        )
