#!/usr/bin/env python3
"""CLI for paper trading."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone

from polymarket_sim.data.models import Market
from polymarket_sim.execution.paper_trader import PaperTrader
from polymarket_sim.signals.aggregator import SignalAggregator
from polymarket_sim.simulator.exchange import SimulatedExchange
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.signal_strategy import SignalStrategy
from polymarket_sim.data.collectors.websocket_feed import WebsocketFeed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markets", required=True)
    parser.add_argument("--strategy", default="signal_strategy")
    parser.add_argument("--capital", type=float, default=10000)
    parser.add_argument("--duration", type=int, default=24)
    parser.add_argument("--log-file", default="logs/paper_trade.log")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    markets = []
    for m in args.markets.split(","):
        markets.append(
            Market(
                condition_id=m,
                question="Paper trade market",
                outcomes=["YES", "NO"],
                token_ids=[f"{m}_yes", f"{m}_no"],
                active=True,
                volume=10000,
                liquidity=5000,
                end_date=datetime.now(tz=timezone.utc) + timedelta(days=1),
                tags=[],
            )
        )

    trader = PaperTrader(
        portfolio=Portfolio(cash=args.capital),
        exchange=SimulatedExchange(),
        feed=WebsocketFeed(),
        strategy=SignalStrategy(),
        signal_engine=SignalAggregator(),
    )

    asyncio.run(trader.start(markets, duration_hours=args.duration, resume=args.resume))


if __name__ == "__main__":
    main()
