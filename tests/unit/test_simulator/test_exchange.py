from datetime import datetime, timezone

import pytest

from polymarket_sim.data.models import Order, OrderBookLevel
from polymarket_sim.simulator.exchange import SimulatedExchange


def _order(side, price, size, order_type="GTC"):
    return Order(
        id=f"o{side}{price}",
        market_id="m1",
        token_id="t1",
        side=side,
        price=price,
        size=size,
        order_type=order_type,
        status="PENDING",
        created_at=datetime.now(tz=timezone.utc),
    )


def test_order_matching():
    ex = SimulatedExchange()
    book = ex.get_order_book("t1")
    book.asks = [OrderBookLevel(price=0.54, size=10)]
    trade = ex.submit_order(_order("BUY", 0.55, 5))
    assert trade is not None
    assert trade.price == 0.54


def test_partial_fill_and_remainder_on_book():
    ex = SimulatedExchange()
    book = ex.get_order_book("t1")
    book.asks = [OrderBookLevel(price=0.54, size=60)]
    order = _order("BUY", 0.55, 100)
    trade = ex.submit_order(order)
    assert trade.size == 60
    remaining_book = ex.get_order_book("t1")
    assert remaining_book.bids[0].size == 40


def test_fok_rejection():
    ex = SimulatedExchange()
    book = ex.get_order_book("t1")
    book.asks = [OrderBookLevel(price=0.54, size=60)]
    order = _order("BUY", 0.55, 100, order_type="FOK")
    trade = ex.submit_order(order)
    assert trade is None


def test_market_impact_walks_book():
    ex = SimulatedExchange()
    book = ex.get_order_book("t1")
    book.asks = [
        OrderBookLevel(price=0.54, size=10),
        OrderBookLevel(price=0.55, size=10),
        OrderBookLevel(price=0.56, size=10),
    ]
    order = _order("BUY", 0.56, 25)
    trade = ex.submit_order(order)
    assert trade.size == 25
    assert trade.price == 0.56
