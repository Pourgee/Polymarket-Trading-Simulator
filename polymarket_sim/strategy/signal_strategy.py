"""Signal-threshold strategy."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.base import Strategy, TradeDecision
from polymarket_sim.strategy.kelly import KellyPositionSizer


@dataclass
class SignalStrategy(Strategy):
    min_edge: float = 0.05
    min_confidence: float = 0.4
    min_liquidity: float = 1000.0
    min_time_to_resolution_hours: int = 24
    exit_confidence: float = 0.2
    stop_loss: float = 0.15
    take_profit: float = 0.2
    order_type: str = "GTC"
    sizer: KellyPositionSizer = field(default_factory=KellyPositionSizer)

    def evaluate(self, signal: Signal, portfolio: Portfolio, market: Market) -> Optional[TradeDecision]:
        if signal.direction == "NEUTRAL":
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "neutral")

        if signal.confidence < self.min_confidence:
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "low_confidence")

        edge = signal.metadata.get("edge", 0.0)
        if abs(edge) < self.min_edge:
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "low_edge")

        if market.liquidity < self.min_liquidity:
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "low_liquidity")

        time_to_resolution = (market.end_date - datetime.now(tz=timezone.utc)).total_seconds() / 3600
        if time_to_resolution < self.min_time_to_resolution_hours:
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "too_close")

        existing = portfolio.get_position(market.condition_id)
        if existing and existing.size > 0:
            # exit conditions
            if signal.confidence < self.exit_confidence:
                return TradeDecision("SELL", existing.token_id, existing.side, existing.size, None, "FAK", "exit_confidence")
            if edge < 0:
                return TradeDecision("SELL", existing.token_id, existing.side, existing.size, None, "FAK", "edge_flip")

        size = self.sizer.calculate_size(signal, portfolio, market)
        if size <= 0:
            return TradeDecision("HOLD", "", "LONG", 0.0, None, "GTC", "size_zero")

        return TradeDecision(
            action="BUY",
            token_id=market.token_ids[0],
            side="LONG" if signal.direction == "LONG" else "SHORT",
            size=size,
            limit_price=signal.metadata.get("market_price"),
            order_type=self.order_type,
            reason="entry",
        )
