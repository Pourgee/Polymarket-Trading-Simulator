"""Fee model for simulated trading."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict

from polymarket_sim.data.models import Order


@dataclass
class FeeModel:
    """Compute trading fees based on market type."""

    overrides: Dict[str, float] = field(default_factory=dict)

    def calculate_fee(self, order: Order, is_maker: bool, market_type: str) -> float:
        if market_type in self.overrides:
            return order.price * order.size * self.overrides[market_type]

        if market_type == "standard":
            return 0.0

        if market_type == "crypto":
            if is_maker:
                return 0.0
            # highest at 50% probability, taper to 0 at edges
            price = order.price
            fee_pct = 0.03 * (1 - abs(price - 0.5) / 0.5)
            return order.price * order.size * max(0.0, fee_pct)

        return 0.0
