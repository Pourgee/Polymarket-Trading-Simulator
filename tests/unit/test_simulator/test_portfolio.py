from datetime import datetime, timezone

import pytest

from polymarket_sim.data.models import Trade
from polymarket_sim.simulator.portfolio import Portfolio


def test_portfolio_pnl():
    portfolio = Portfolio(cash=1000)
    trade = Trade(
        id="t1",
        order_id="o1",
        market_id="m1",
        side="BUY",
        price=0.6,
        size=50,
        fee=0.0,
        timestamp=datetime.now(tz=timezone.utc),
    )
    portfolio.update_from_trade(trade)
    portfolio.mark_to_market({"m1": 0.7})
    pos = portfolio.positions["m1"]
    assert pos.unrealized_pnl == pytest.approx(5.0)


def test_resolution():
    portfolio = Portfolio(cash=10)
    trade = Trade(
        id="t1",
        order_id="o1",
        market_id="m1",
        side="BUY",
        price=0.6,
        size=10,
        fee=0.0,
        timestamp=datetime.now(tz=timezone.utc),
    )
    portfolio.update_from_trade(trade)
    portfolio.resolve_market("m1", "m1")
    assert portfolio.cash == 14.0
    assert "m1" not in portfolio.positions
