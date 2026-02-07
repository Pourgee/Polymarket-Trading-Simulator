from datetime import datetime, timezone

import pytest

from polymarket_sim.config import Config
from polymarket_sim.data.models import Market
from polymarket_sim.signals.news_signal import NewsSignalGenerator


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
async def test_news_signal_heuristic():
    config = Config(overrides={"llm": {"endpoint": None, "api_key": None}})
    gen = NewsSignalGenerator(config=config, edge_threshold=0.01)
    market = _market()
    signal = await gen.generate(market, {"news": "Big win and surge ahead", "market_price": 0.4})
    assert signal is not None
    assert signal.direction == "LONG"


@pytest.mark.asyncio
async def test_news_signal_no_edge():
    config = Config(overrides={"llm": {"endpoint": None, "api_key": None}})
    gen = NewsSignalGenerator(config=config, edge_threshold=0.2)
    market = _market()
    signal = await gen.generate(market, {"news": "slight win", "market_price": 0.5})
    assert signal is None
