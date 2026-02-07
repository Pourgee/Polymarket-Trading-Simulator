"""WebSocket feed for real-time market data."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional

import websockets

from polymarket_sim.config import Config
from datetime import datetime, timezone

from polymarket_sim.data.models import OrderBook, OrderBookLevel, PricePoint

logger = logging.getLogger(__name__)

PriceCallback = Callable[[str, PricePoint], Awaitable[None]]
BookCallback = Callable[[str, OrderBook], Awaitable[None]]


class WebsocketFeed:
    """Async WebSocket feed with auto-reconnect and callbacks."""

    def __init__(
        self,
        config: Optional[Config] = None,
        url: Optional[str] = None,
        time_fn: Any = time.monotonic,
    ) -> None:
        self.config = config or Config()
        self.url = url or self.config.api.ws_market_url
        self._time_fn = time_fn
        self._price_callbacks: List[PriceCallback] = []
        self._book_callbacks: List[BookCallback] = []
        self._subscriptions: set[str] = set()
        self._stop_event = asyncio.Event()

    def on_price_update(self, callback: PriceCallback) -> None:
        self._price_callbacks.append(callback)

    def on_book_update(self, callback: BookCallback) -> None:
        self._book_callbacks.append(callback)

    async def subscribe(self, token_id: str) -> None:
        self._subscriptions.add(token_id)

    async def unsubscribe(self, token_id: str) -> None:
        self._subscriptions.discard(token_id)

    async def stop(self) -> None:
        self._stop_event.set()

    async def _send_subscriptions(self, ws: Any) -> None:
        for token_id in self._subscriptions:
            message = {"type": "subscribe", "channel": "price", "assets_id": token_id}
            await ws.send(json.dumps(message))

    async def _handle_message(self, message: str) -> None:
        data = json.loads(message)
        token_id = data.get("token_id") or data.get("assets_id") or ""
        if "bids" in data or "asks" in data:
            bids = [OrderBookLevel(price=float(b[0]), size=float(b[1])) for b in data.get("bids", [])]
            asks = [OrderBookLevel(price=float(a[0]), size=float(a[1])) for a in data.get("asks", [])]
            book = OrderBook(bids=bids, asks=asks)
            for cb in self._book_callbacks:
                await cb(token_id, book)
            return

        if "price" in data:
            ts = data.get("timestamp")
            if isinstance(ts, (int, float)):
                timestamp = datetime.fromtimestamp(ts, tz=timezone.utc)
            elif isinstance(ts, str):
                try:
                    timestamp = datetime.fromisoformat(ts)
                except ValueError:
                    timestamp = datetime.fromtimestamp(self._time_fn(), tz=timezone.utc)
            else:
                timestamp = datetime.fromtimestamp(self._time_fn(), tz=timezone.utc)

            point = PricePoint(
                timestamp=timestamp,
                price=float(data["price"]),
                volume=float(data.get("volume", 0)),
            )
            for cb in self._price_callbacks:
                await cb(token_id, point)

    async def run(self) -> None:
        backoff = 1
        while not self._stop_event.is_set():
            try:
                async with websockets.connect(self.url) as ws:
                    await self._send_subscriptions(ws)
                    backoff = 1
                    while not self._stop_event.is_set():
                        try:
                            msg = await asyncio.wait_for(ws.recv(), timeout=30)
                        except asyncio.TimeoutError:
                            await ws.ping()
                            continue
                        await self._handle_message(msg)
            except Exception as exc:  # noqa: BLE001
                logger.warning("websocket_error", extra={"error": str(exc)})
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)
