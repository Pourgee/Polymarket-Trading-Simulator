from datetime import datetime, timezone

import pytest

from polymarket_sim.data.models import (
    Market,
    Order,
    OrderBook,
    OrderBookLevel,
    PortfolioSnapshot,
    Position,
    PricePoint,
    Signal,
    Trade,
)


def test_market_validates_non_empty_lists():
    now = datetime.now(tz=timezone.utc)
    market = Market(
        condition_id="c1",
        question="Will it rain?",
        outcomes=["YES", "NO"],
        token_ids=["t1", "t2"],
        active=True,
        volume=10.0,
        liquidity=5.0,
        end_date=now,
        tags=["weather"],
    )
    assert market.condition_id == "c1"


def test_market_rejects_empty_lists():
    now = datetime.now(tz=timezone.utc)
    with pytest.raises(ValueError):
        Market(
            condition_id="c1",
            question="Will it rain?",
            outcomes=[],
            token_ids=["t1"],
            active=True,
            volume=10.0,
            liquidity=5.0,
            end_date=now,
            tags=[],
        )


def test_orderbook_computes_spread_and_midpoint():
    book = OrderBook(
        bids=[OrderBookLevel(price=0.48, size=100)],
        asks=[OrderBookLevel(price=0.52, size=100)],
    )
    assert book.spread == pytest.approx(0.04)
    assert book.midpoint == pytest.approx(0.50)


def test_price_point_validation():
    now = datetime.now(tz=timezone.utc)
    point = PricePoint(timestamp=now, price=0.75, volume=100)
    assert point.price == 0.75


def test_order_and_trade_serialization():
    now = datetime.now(tz=timezone.utc)
    order = Order(
        id="o1",
        market_id="m1",
        token_id="t1",
        side="BUY",
        price=0.55,
        size=10,
        order_type="GTC",
        status="PENDING",
        created_at=now,
    )
    trade = Trade(
        id="tr1",
        order_id=order.id,
        market_id=order.market_id,
        side="BUY",
        price=0.55,
        size=10,
        fee=0.0,
        timestamp=now,
    )
    assert trade.order_id == "o1"


def test_signal_defaults_and_validation():
    now = datetime.now(tz=timezone.utc)
    signal = Signal(
        source="test",
        market_id="m1",
        direction="LONG",
        strength=0.7,
        confidence=0.8,
        timestamp=now,
    )
    assert signal.metadata == {}


def test_portfolio_snapshot_valid():
    now = datetime.now(tz=timezone.utc)
    position = Position(
        market_id="m1",
        token_id="t1",
        side="LONG",
        size=10,
        avg_entry_price=0.6,
        current_price=0.7,
        unrealized_pnl=1.0,
    )
    snap = PortfolioSnapshot(
        timestamp=now,
        cash=100.0,
        positions=[position],
        total_value=107.0,
        unrealized_pnl=1.0,
        realized_pnl=0.0,
    )
    assert snap.total_value == 107.0
