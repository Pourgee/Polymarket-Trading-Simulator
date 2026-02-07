from datetime import datetime, timezone

import pytest

from polymarket_sim.data.models import Market
from polymarket_sim.signals.sentiment import SentimentSignal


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
async def test_sentiment_signal_long():
    signaler = SentimentSignal(edge_threshold=0.1)
    signal = await signaler.generate(_market(), {"volume_change": 0.2, "price_velocity": 0.1, "book_imbalance": 0.2})
    assert signal is not None
    assert signal.direction == "LONG"


@pytest.mark.asyncio
async def test_sentiment_signal_none():
    signaler = SentimentSignal(edge_threshold=0.5)
    signal = await signaler.generate(_market(), {"volume_change": 0.01, "price_velocity": 0.01, "book_imbalance": 0.0})
    assert signal is None
