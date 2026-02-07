import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.execution.paper_trader import PaperTrader
from polymarket_sim.signals.aggregator import SignalAggregator
from polymarket_sim.simulator.exchange import SimulatedExchange
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.signal_strategy import SignalStrategy


class DummySignal:
    name = "dummy"

    async def generate(self, market: Market, context: dict):
        return Signal(
            source=self.name,
            market_id=market.condition_id,
            direction="LONG",
            strength=0.6,
            confidence=0.8,
            timestamp=datetime.now(tz=timezone.utc),
            metadata={"edge": 0.1, "market_price": 0.5, "estimated_prob": 0.7},
        )

    def confidence_calibration(self, historical_signals):
        return 0.5


class DummyFeed:
    async def subscribe(self, token_id: str) -> None:
        return None

    def on_price_update(self, callback):
        return None

    async def run(self):
        await asyncio.sleep(0.1)

    async def stop(self):
        return None


@pytest.mark.asyncio
async def test_paper_trading_loop(tmp_path):
    market = Market(
        condition_id="m1",
        question="Paper",
        outcomes=["YES", "NO"],
        token_ids=["t1", "t2"],
        active=True,
        volume=10000,
        liquidity=5000,
        end_date=datetime.now(tz=timezone.utc) + timedelta(days=1),
        tags=[],
    )

    trader = PaperTrader(
        portfolio=Portfolio(cash=10000),
        exchange=SimulatedExchange(),
        feed=DummyFeed(),
        strategy=SignalStrategy(),
        signal_engine=SignalAggregator(),
        interval_seconds=1,
        checkpoint_path=str(tmp_path / "checkpoint.json"),
    )
    trader.signal_engine.add_generator(DummySignal(), weight=1.0)

    await trader.start([market], duration_hours=0)
