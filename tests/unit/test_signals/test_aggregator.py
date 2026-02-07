from datetime import datetime, timedelta, timezone

import pytest

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.aggregator import SignalAggregator


def _market():
    return Market(
        condition_id="m1",
        question="Will X happen?",
        outcomes=["YES", "NO"],
        token_ids=["t1", "t2"],
        active=True,
        volume=1000,
        liquidity=500,
        end_date=datetime.now(tz=timezone.utc),
        tags=[],
    )


@pytest.mark.asyncio
async def test_aggregator_weights_and_conflict():
    agg = SignalAggregator(min_confidence=0.3)

    class DummyGen:
        def __init__(self, name, signal):
            self.name = name
            self._signal = signal

        async def generate(self, market, context):
            return self._signal

        def confidence_calibration(self, historical_signals):
            return 0.5

    now = datetime.now(tz=timezone.utc)
    s1 = Signal(source="g1", market_id="m1", direction="LONG", strength=0.8, confidence=0.8, timestamp=now, metadata={"edge": 0.1, "market_price": 0.6})
    s2 = Signal(source="g2", market_id="m1", direction="SHORT", strength=0.6, confidence=0.6, timestamp=now, metadata={"edge": -0.1, "market_price": 0.6})
    agg.add_generator(DummyGen("g1", s1), weight=0.7)
    agg.add_generator(DummyGen("g2", s2), weight=0.3)

    signal = await agg.aggregate(_market(), {"market_price": 0.6})
    assert signal.direction in ("LONG", "SHORT")
    assert signal.confidence <= 0.8


@pytest.mark.asyncio
async def test_aggregator_ttl_and_decay():
    agg = SignalAggregator(ttl_minutes=60, decay_lambda=0.693147 / 60.0)

    class DummyGen:
        def __init__(self, name, signal):
            self.name = name
            self._signal = signal

        async def generate(self, market, context):
            return self._signal

        def confidence_calibration(self, historical_signals):
            return 0.5

    past = datetime.now(tz=timezone.utc) - timedelta(minutes=120)
    s1 = Signal(source="g1", market_id="m1", direction="LONG", strength=0.8, confidence=0.8, timestamp=past, metadata={"edge": 0.1, "market_price": 0.6})
    agg.add_generator(DummyGen("g1", s1), weight=1.0)
    signal = await agg.aggregate(_market(), {"market_price": 0.6})
    assert signal.direction == "NEUTRAL"


@pytest.mark.asyncio
async def test_edge_calculation_and_stale():
    agg = SignalAggregator()

    class DummyGen:
        def __init__(self, name, signal):
            self.name = name
            self._signal = signal

        async def generate(self, market, context):
            return self._signal

        def confidence_calibration(self, historical_signals):
            return 0.5

    now = datetime.now(tz=timezone.utc)
    s1 = Signal(source="g1", market_id="m1", direction="LONG", strength=0.8, confidence=0.8, timestamp=now, metadata={"edge": 0.1, "market_price": 0.6})
    agg.add_generator(DummyGen("g1", s1), weight=1.0)

    signal = await agg.aggregate(_market(), {"market_price": 0.7})
    assert signal.direction == "NEUTRAL"
