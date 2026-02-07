from datetime import datetime, timezone

from polymarket_sim.data.models import Order, OrderBook, OrderBookLevel
from polymarket_sim.simulator.slippage import SlippageModel


def _order(side, size):
    return Order(
        id="o1",
        market_id="m1",
        token_id="t1",
        side=side,
        price=0.5,
        size=size,
        order_type="GTC",
        status="PENDING",
        created_at=datetime.now(tz=timezone.utc),
    )


def _book():
    return OrderBook(
        bids=[OrderBookLevel(price=0.49, size=100)],
        asks=[OrderBookLevel(price=0.51, size=100)],
    )


def test_fixed_slippage():
    model = SlippageModel(model="fixed", bps=10)
    price = model.estimate_slippage(_order("BUY", 10), _book())
    assert price > 0.5


def test_linear_slippage():
    model = SlippageModel(model="linear", linear_coeff=0.2)
    price = model.estimate_slippage(_order("BUY", 50), _book())
    assert price > 0.5


def test_sqrt_slippage():
    model = SlippageModel(model="sqrt", sqrt_coeff=0.2)
    price = model.estimate_slippage(_order("BUY", 50), _book())
    assert price > 0.5
