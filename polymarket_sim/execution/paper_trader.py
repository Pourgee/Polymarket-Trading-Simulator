"""Paper trading executor."""

from __future__ import annotations

import asyncio
import json
import logging
import signal
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from rich.console import Console

from polymarket_sim.data.collectors.websocket_feed import WebsocketFeed
from polymarket_sim.data.models import Market
from polymarket_sim.simulator.exchange import SimulatedExchange
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.base import Strategy

logger = logging.getLogger(__name__)


@dataclass
class PaperTrader:
    """Run strategy against live prices with simulated execution."""

    portfolio: Portfolio
    exchange: SimulatedExchange
    feed: WebsocketFeed
    strategy: Strategy
    signal_engine: any
    interval_seconds: int = 300
    checkpoint_path: str = "state/paper_trade_checkpoint.json"
    console: Console = Console()

    async def start(self, markets: List[Market], duration_hours: int, resume: bool = False) -> None:
        if resume:
            self._load_checkpoint()

        stop_event = asyncio.Event()

        def _stop(*_):
            stop_event.set()

        signal.signal(signal.SIGINT, _stop)

        for m in markets:
            await self.feed.subscribe(m.token_ids[0])

        latest_prices: dict[str, float] = {}

        async def on_price(token_id, point):
            latest_prices[token_id] = point.price

        self.feed.on_price_update(on_price)

        task = asyncio.create_task(self.feed.run())
        start_time = datetime.now(tz=timezone.utc)

        try:
            while not stop_event.is_set():
                now = datetime.now(tz=timezone.utc)
                if now - start_time > timedelta(hours=duration_hours):
                    break
                for m in markets:
                    # Placeholder: decision logic here
                    token_id = m.token_ids[0]
                    price = latest_prices.get(token_id, 0.5)
                    sig = await self.signal_engine.aggregate(m, {"market_price": price})
                    decision = self.strategy.evaluate(sig, self.portfolio, m)
                    if decision and decision.action != "HOLD":
                        self.console.log(f"Paper trade: {decision}")
                await asyncio.sleep(self.interval_seconds)
                self._write_checkpoint()
        finally:
            await self.feed.stop()
            task.cancel()
            self._write_checkpoint()

    def _write_checkpoint(self) -> None:
        path = Path(self.checkpoint_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "cash": self.portfolio.cash,
            "positions": [p.model_dump() for p in self.portfolio.positions.values()],
            "realized_pnl": self.portfolio.realized_pnl,
        }
        path.write_text(json.dumps(payload))

    def _load_checkpoint(self) -> None:
        path = Path(self.checkpoint_path)
        if not path.exists():
            return
        data = json.loads(path.read_text())
        self.portfolio.cash = data.get("cash", self.portfolio.cash)
        self.portfolio.realized_pnl = data.get("realized_pnl", 0.0)
