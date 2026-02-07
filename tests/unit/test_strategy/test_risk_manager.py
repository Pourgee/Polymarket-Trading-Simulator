from datetime import datetime, timezone

from polymarket_sim.data.models import Position
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.base import TradeDecision
from polymarket_sim.strategy.risk_manager import RiskManager


def test_per_market_exposure_block():
    portfolio = Portfolio(cash=10000)
    portfolio.positions["m1"] = Position(
        market_id="m1",
        token_id="t1",
        side="LONG",
        size=100,
        avg_entry_price=1.0,
        current_price=1.0,
        unrealized_pnl=0.0,
    )
    decision = TradeDecision("BUY", "t1", "LONG", 600, None, "GTC", "test")
    rm = RiskManager(per_market_exposure=0.05)
    allowed, reason = rm.check(decision, portfolio)
    assert allowed is False
    assert reason == "per_market_exposure"


def test_circuit_breaker():
    portfolio = Portfolio(cash=10000)
    portfolio.daily_loss_pct = 0.06
    decision = TradeDecision("BUY", "t1", "LONG", 100, None, "GTC", "test")
    rm = RiskManager(circuit_breaker=0.05)
    allowed, reason = rm.check(decision, portfolio)
    assert allowed is False
    assert reason == "circuit_breaker"


def test_stop_loss_trigger():
    portfolio = Portfolio(cash=10000)
    portfolio.positions["m1"] = Position(
        market_id="m1",
        token_id="t1",
        side="LONG",
        size=10,
        avg_entry_price=1.0,
        current_price=0.8,
        unrealized_pnl=-2.0,
    )
    rm = RiskManager(stop_loss=0.15)
    decisions = rm.check_stop_losses(portfolio)
    assert len(decisions) == 1
    assert decisions[0].reason == "stop_loss"
