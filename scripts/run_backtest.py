#!/usr/bin/env python3
"""CLI to run a backtest with synthetic data."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from polymarket_sim.data.models import Market
from polymarket_sim.signals.aggregator import SignalAggregator
from polymarket_sim.simulator.backtest_engine import BacktestEngine
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.kelly import KellyPositionSizer
from polymarket_sim.strategy.risk_manager import RiskManager
from polymarket_sim.strategy.signal_strategy import SignalStrategy


class SimpleSignal:
    name = "simple"

    async def generate(self, market: Market, context: dict):
        price = context.get("market_price", 0.5)
        if price < 0.6:
            from polymarket_sim.data.models import Signal
            from datetime import datetime, timezone

            return Signal(
                source=self.name,
                market_id=market.condition_id,
                direction="LONG",
                strength=0.6,
                confidence=0.6,
                timestamp=datetime.now(tz=timezone.utc),
                metadata={"edge": 0.1, "market_price": price, "estimated_prob": 0.7},
            )
        return None

    def confidence_calibration(self, historical_signals):
        return 0.5


def build_synthetic(market_id: str, start: datetime, end: datetime) -> pd.DataFrame:
    dates = pd.date_range(start=start, end=end, freq="D", tz=timezone.utc)
    prices = [0.55 + 0.01 * (i % 5) for i in range(len(dates))]
    return pd.DataFrame({"timestamp": dates, "price": prices, "volume": 100})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--markets", default="demo")
    parser.add_argument("--strategy", default="signal_strategy")
    parser.add_argument("--initial-capital", type=float, default=10000)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    start = datetime.fromisoformat(args.start).replace(tzinfo=timezone.utc)
    end = datetime.fromisoformat(args.end).replace(tzinfo=timezone.utc)

    market_ids = [m.strip() for m in args.markets.split(",")]
    markets = {}
    data = {}
    for mid in market_ids:
        markets[mid] = Market(
            condition_id=mid,
            question="Synthetic market",
            outcomes=["YES", "NO"],
            token_ids=[f"{mid}_yes", f"{mid}_no"],
            active=True,
            volume=10000,
            liquidity=5000,
            end_date=end + timedelta(days=30),
            tags=[],
        )
        data[mid] = build_synthetic(mid, start, end)

    portfolio = Portfolio(cash=args.initial_capital)
    sizer = KellyPositionSizer()
    strategy = SignalStrategy(sizer=sizer)
    risk = RiskManager()
    agg = SignalAggregator()
    agg.add_generator(SimpleSignal(), weight=1.0)

    engine = BacktestEngine(portfolio=portfolio, strategy=strategy, signals=agg, risk_manager=risk)
    result = engine.run(start, end, markets, data)

    # run is async
    import asyncio

    result = asyncio.run(result)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(result.model_dump_json())


if __name__ == "__main__":
    main()
