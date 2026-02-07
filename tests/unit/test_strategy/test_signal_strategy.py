from datetime import datetime, timedelta, timezone

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.signal_strategy import SignalStrategy


def _market(liquidity=2000, end_hours=48):
    return Market(
        condition_id="m1",
        question="Will X happen?",
        outcomes=["YES", "NO"],
        token_ids=["t1", "t2"],
        active=True,
        volume=1000,
        liquidity=liquidity,
        end_date=datetime.now(tz=timezone.utc) + timedelta(hours=end_hours),
        tags=[],
    )


def test_strategy_hold_on_low_confidence():
    strat = SignalStrategy()
    signal = Signal(
        source="agg",
        market_id="m1",
        direction="LONG",
        strength=0.6,
        confidence=0.2,
        timestamp=datetime.now(tz=timezone.utc),
        metadata={"edge": 0.1, "market_price": 0.6},
    )
    decision = strat.evaluate(signal, Portfolio(cash=1000), _market())
    assert decision.action == "HOLD"


def test_strategy_hold_on_low_liquidity():
    strat = SignalStrategy()
    signal = Signal(
        source="agg",
        market_id="m1",
        direction="LONG",
        strength=0.6,
        confidence=0.8,
        timestamp=datetime.now(tz=timezone.utc),
        metadata={"edge": 0.1, "market_price": 0.6},
    )
    decision = strat.evaluate(signal, Portfolio(cash=1000), _market(liquidity=10))
    assert decision.action == "HOLD"


def test_strategy_buy_flow():
    strat = SignalStrategy()
    signal = Signal(
        source="agg",
        market_id="m1",
        direction="LONG",
        strength=0.6,
        confidence=0.8,
        timestamp=datetime.now(tz=timezone.utc),
        metadata={"edge": 0.1, "market_price": 0.6, "estimated_prob": 0.7},
    )
    decision = strat.evaluate(signal, Portfolio(cash=10000), _market())
    assert decision.action == "BUY"
