"""Risk management controls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from polymarket_sim.data.models import Signal
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.base import TradeDecision


@dataclass
class RiskManager:
    per_market_exposure: float = 0.05
    total_exposure: float = 0.40
    daily_loss_limit: float = 0.03
    stop_loss: float = 0.15
    circuit_breaker: float = 0.05
    correlation_guard: Dict[str, List[str]] | None = None

    def check(self, decision: TradeDecision, portfolio: Portfolio) -> Tuple[bool, str]:
        if portfolio.daily_loss_pct >= self.circuit_breaker:
            return False, "circuit_breaker"

        if portfolio.daily_loss_pct >= self.daily_loss_limit:
            return False, "daily_loss_limit"

        if decision.action == "HOLD":
            return True, "hold"

        market_exposure = portfolio.exposure_by_market.get(decision.token_id, 0.0)
        if market_exposure + decision.size > portfolio.total_value * self.per_market_exposure:
            return False, "per_market_exposure"

        if portfolio.total_exposure + decision.size > portfolio.total_value * self.total_exposure:
            return False, "total_exposure"

        if self.correlation_guard:
            for market, correlated in self.correlation_guard.items():
                if decision.token_id in correlated and portfolio.has_exposure(market):
                    return False, "correlation_guard"

        return True, "allowed"

    def check_stop_losses(self, portfolio: Portfolio) -> List[TradeDecision]:
        decisions: List[TradeDecision] = []
        for position in portfolio.positions.values():
            if position.avg_entry_price <= 0:
                continue
            drawdown = (position.avg_entry_price - position.current_price) / position.avg_entry_price
            if drawdown >= self.stop_loss:
                decisions.append(
                    TradeDecision(
                        action="SELL",
                        token_id=position.token_id,
                        side=position.side,
                        size=position.size,
                        limit_price=None,
                        order_type="FAK",
                        reason="stop_loss",
                    )
                )
        return decisions
