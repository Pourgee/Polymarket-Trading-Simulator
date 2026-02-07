from datetime import datetime, timezone

from polymarket_sim.data.models import Order, Trade
from polymarket_sim.simulator.order_manager import OrderManager


def _order():
    return Order(
        id="o1",
        market_id="m1",
        token_id="t1",
        side="BUY",
        price=0.5,
        size=10,
        order_type="GTC",
        status="PENDING",
        created_at=datetime.now(tz=timezone.utc),
    )


def test_order_lifecycle_logged():
    om = OrderManager()
    order = _order()
    om.submit(order)
    om.update_status(order.id, "FILLED")
    assert len(om.events) == 2
    assert om.events[0].status == "SUBMITTED"
    assert om.events[1].status == "FILLED"


def test_record_fill():
    om = OrderManager()
    trade = Trade(
        id="t1",
        order_id="o1",
        market_id="m1",
        side="BUY",
        price=0.5,
        size=10,
        fee=0.0,
        timestamp=datetime.now(tz=timezone.utc),
    )
    om.record_fill(trade)
    assert len(om.fills["o1"]) == 1
