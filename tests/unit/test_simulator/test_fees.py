from datetime import datetime, timezone

from polymarket_sim.data.models import Order
from polymarket_sim.simulator.fees import FeeModel


def _order(price=0.5, size=100):
    return Order(
        id="o1",
        market_id="m1",
        token_id="t1",
        side="BUY",
        price=price,
        size=size,
        order_type="GTC",
        status="PENDING",
        created_at=datetime.now(tz=timezone.utc),
    )


def test_standard_market_fee_zero():
    model = FeeModel()
    fee = model.calculate_fee(_order(), is_maker=False, market_type="standard")
    assert fee == 0.0


def test_crypto_taker_fee():
    model = FeeModel()
    fee = model.calculate_fee(_order(price=0.5), is_maker=False, market_type="crypto")
    assert round(fee, 4) == round(0.5 * 100 * 0.03, 4)
