"""Kelly criterion position sizing."""

from __future__ import annotations

from dataclasses import dataclass

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.simulator.portfolio import Portfolio


@dataclass
class KellyPositionSizer:
    fraction: float = 0.25
    max_position_pct: float = 0.05
    min_position_dollars: float = 10.0

    def calculate_size(self, signal: Signal, portfolio: Portfolio, market: Market) -> float:
        market_price = signal.metadata.get("market_price", 0.5)
        est = signal.metadata.get("estimated_prob")
        if est is None:
            edge = signal.metadata.get("edge", 0.0)
            est = market_price + edge
        p = max(0.0, min(1.0, float(est)))
        b = (1 - market_price) / market_price if market_price > 0 else 0.0
        q = 1 - p
        if b <= 0:
            return 0.0
        f_star = (p * b - q) / b
        f = max(0.0, f_star * self.fraction)
        max_alloc = portfolio.total_value * self.max_position_pct
        dollars = min(f * portfolio.total_value, max_alloc)
        if dollars < self.min_position_dollars:
            return 0.0
        return dollars
