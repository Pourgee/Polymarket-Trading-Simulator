"""Strategy base and decision model."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, Optional

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.simulator.portfolio import Portfolio


@dataclass
class TradeDecision:
    action: Literal["BUY", "SELL", "HOLD"]
    token_id: str
    side: Literal["LONG", "SHORT"]
    size: float
    limit_price: Optional[float]
    order_type: Literal["GTC", "FOK", "FAK"]
    reason: str


class Strategy(ABC):
    """Base strategy interface."""

    @abstractmethod
    def evaluate(self, signal: Signal, portfolio: Portfolio, market: Market) -> Optional[TradeDecision]:
        """Evaluate signal and produce a trade decision."""
