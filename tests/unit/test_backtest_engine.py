from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.aggregator import SignalAggregator
from polymarket_sim.simulator.backtest_engine import BacktestEngine
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.kelly import KellyPositionSizer
from polymarket_sim.strategy.risk_manager import RiskManager
from polymarket_sim.strategy.signal_strategy import SignalStrategy


class DummySignal:
    name = "dummy"

    async def generate(self, market: Market, context: dict):
        price = context.get("market_price", 0.5)
        if price < 0.7:
            return Signal(
                source=self.name,
                market_id=market.condition_id,
                direction="LONG",
                strength=0.6,
                confidence=0.8,
                timestamp=datetime.now(tz=timezone.utc),
                metadata={"edge": 0.1, "market_price": price, "estimated_prob": 0.7},
            )
        return None

    def confidence_calibration(self, historical_signals):
        return 0.5


def _market(mid: str) -> Market:
    return Market(
        condition_id=mid,
        question="Synthetic",
        outcomes=["YES", "NO"],
        token_ids=[f"{mid}_yes", f"{mid}_no"],
        active=True,
        volume=10000,
        liquidity=5000,
        end_date=datetime.now(tz=timezone.utc) + timedelta(days=10),
        tags=[],
    )


@pytest.mark.asyncio
async def test_backtest_with_synthetic_data():
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    end = datetime(2024, 1, 30, tzinfo=timezone.utc)
    dates = pd.date_range(start=start, end=end, freq="D")

    data = {
        "m1": pd.DataFrame({"timestamp": dates, "price": [0.6] * len(dates), "volume": 100}),
    }
    markets = {"m1": _market("m1")}

    portfolio = Portfolio(cash=10000)
    strategy = SignalStrategy(sizer=KellyPositionSizer())
    risk = RiskManager()
    agg = SignalAggregator()
    agg.add_generator(DummySignal(), weight=1.0)

    engine = BacktestEngine(portfolio=portfolio, strategy=strategy, signals=agg, risk_manager=risk, seed=42)
    result = await engine.run(start, end, markets, data, warmup_steps=0)

    assert result.trades
    assert result.snapshots


@pytest.mark.asyncio
async def test_warmup_skips_trades():
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    end = datetime(2024, 1, 10, tzinfo=timezone.utc)
    dates = pd.date_range(start=start, end=end, freq="D")

    data = {"m1": pd.DataFrame({"timestamp": dates, "price": [0.6] * len(dates), "volume": 100})}
    markets = {"m1": _market("m1")}

    portfolio = Portfolio(cash=10000)
    strategy = SignalStrategy(sizer=KellyPositionSizer())
    risk = RiskManager()
    agg = SignalAggregator()
    agg.add_generator(DummySignal(), weight=1.0)

    engine = BacktestEngine(portfolio=portfolio, strategy=strategy, signals=agg, risk_manager=risk, seed=42)
    result = await engine.run(start, end, markets, data, warmup_steps=5)

    # early steps should skip trades
    assert len(result.trades) <= len(dates) - 5
