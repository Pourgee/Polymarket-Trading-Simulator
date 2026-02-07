from datetime import datetime, timezone

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.kelly import KellyPositionSizer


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


def test_kelly_sizer_exact():
    sizer = KellyPositionSizer(fraction=0.25, max_position_pct=0.05, min_position_dollars=10)
    signal = Signal(
        source="agg",
        market_id="m1",
        direction="LONG",
        strength=0.5,
        confidence=0.5,
        timestamp=datetime.now(tz=timezone.utc),
        metadata={"estimated_prob": 0.7, "market_price": 0.6},
    )
    portfolio = Portfolio(cash=10000)
    dollars = sizer.calculate_size(signal, portfolio, _market())
    # Kelly f* for p=0.7, b=(1-p)/p? b = (1-price)/price = 0.4/0.6=0.6667
    # f* = (p*b - q)/b = (0.7*0.6667 - 0.3)/0.6667 = 0.25
    # fractional 0.25 => 0.0625 of capital, capped at 5%
    assert dollars == 500.0
