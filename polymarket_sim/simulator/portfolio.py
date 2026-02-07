"""Portfolio state tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional

from polymarket_sim.data.models import PortfolioSnapshot, Position, Trade


@dataclass
class Portfolio:
    cash: float = 0.0
    positions: Dict[str, Position] = field(default_factory=dict)
    realized_pnl: float = 0.0
    fees_paid: float = 0.0
    daily_loss_pct: float = 0.0

    @property
    def total_value(self) -> float:
        return self.cash + sum(p.size * p.current_price for p in self.positions.values())

    @property
    def total_exposure(self) -> float:
        return sum(p.size * p.current_price for p in self.positions.values())

    @property
    def exposure_by_market(self) -> Dict[str, float]:
        return {k: p.size * p.current_price for k, p in self.positions.items()}

    def get_position(self, market_id: str) -> Optional[Position]:
        return self.positions.get(market_id)

    def has_exposure(self, market_id: str) -> bool:
        return market_id in self.positions

    def update_from_trade(self, trade: Trade) -> None:
        cost = trade.price * trade.size
        if trade.side == "BUY":
            self.cash -= cost + trade.fee
            self.fees_paid += trade.fee
            pos = self.positions.get(trade.market_id)
            if pos:
                total_cost = pos.avg_entry_price * pos.size + cost
                pos.size += trade.size
                pos.avg_entry_price = total_cost / pos.size
                pos.current_price = trade.price
                pos.unrealized_pnl = (pos.current_price - pos.avg_entry_price) * pos.size
            else:
                self.positions[trade.market_id] = Position(
                    market_id=trade.market_id,
                    token_id=trade.market_id,
                    side="LONG",
                    size=trade.size,
                    avg_entry_price=trade.price,
                    current_price=trade.price,
                    unrealized_pnl=0.0,
                )
        else:  # SELL
            self.cash += cost - trade.fee
            self.fees_paid += trade.fee
            pos = self.positions.get(trade.market_id)
            if pos:
                realized = (trade.price - pos.avg_entry_price) * trade.size
                self.realized_pnl += realized
                pos.size -= trade.size
                pos.current_price = trade.price
                if pos.size <= 0:
                    self.positions.pop(trade.market_id, None)
                else:
                    pos.unrealized_pnl = (pos.current_price - pos.avg_entry_price) * pos.size

    def mark_to_market(self, prices: Dict[str, float]) -> None:
        for market_id, pos in self.positions.items():
            if market_id in prices:
                pos.current_price = prices[market_id]
                pos.unrealized_pnl = (pos.current_price - pos.avg_entry_price) * pos.size

    def get_snapshot(self) -> PortfolioSnapshot:
        return PortfolioSnapshot(
            timestamp=datetime.now(tz=timezone.utc),
            cash=self.cash,
            positions=list(self.positions.values()),
            total_value=self.total_value,
            unrealized_pnl=sum(p.unrealized_pnl for p in self.positions.values()),
            realized_pnl=self.realized_pnl,
        )

    def resolve_market(self, market_id: str, winning_token_id: str) -> None:
        pos = self.positions.get(market_id)
        if not pos:
            return
        if pos.token_id == winning_token_id:
            self.cash += pos.size * 1.0
        self.positions.pop(market_id, None)
