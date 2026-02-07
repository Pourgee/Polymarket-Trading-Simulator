"""Slippage and market impact models."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from polymarket_sim.data.models import Order, OrderBook, Trade


@dataclass
class SlippageModel:
    model: Literal["fixed", "linear", "sqrt"] = "fixed"
    bps: float = 5.0
    linear_coeff: float = 0.1
    sqrt_coeff: float = 0.05

    def estimate_slippage(self, order: Order, book: OrderBook) -> float:
        midpoint = book.midpoint or order.price
        if self.model == "fixed":
            delta = midpoint * (self.bps / 10000.0)
        elif self.model == "linear":
            liquidity = sum(l.size for l in (book.asks if order.side == "BUY" else book.bids)) or 1.0
            delta = midpoint * self.linear_coeff * (order.size / liquidity)
        else:
            adv = sum(l.size for l in (book.asks if order.side == "BUY" else book.bids)) or 1.0
            delta = midpoint * self.sqrt_coeff * math.sqrt(order.size / adv)

        return midpoint + delta if order.side == "BUY" else midpoint - delta

    def apply_slippage(self, order: Order, book: OrderBook) -> Trade:
        price = self.estimate_slippage(order, book)
        return Trade(
            id=f"slip_{order.id}",
            order_id=order.id,
            market_id=order.market_id,
            side=order.side,
            price=price,
            size=order.size,
            fee=0.0,
            timestamp=datetime.now(tz=timezone.utc),
        )
