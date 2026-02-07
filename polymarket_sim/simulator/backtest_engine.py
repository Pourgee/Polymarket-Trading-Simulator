"""Backtesting engine for historical simulations."""

from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pydantic import BaseModel

from polymarket_sim.data.models import Market, PortfolioSnapshot, Signal, Trade
from polymarket_sim.simulator.portfolio import Portfolio
from polymarket_sim.strategy.base import TradeDecision
from polymarket_sim.strategy.risk_manager import RiskManager

logger = logging.getLogger(__name__)


class BacktestResult(BaseModel):
    snapshots: List[PortfolioSnapshot]
    trades: List[Trade]
    signals: List[Signal]
    risk_decisions: List[Dict[str, Any]]

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([s.model_dump() for s in self.snapshots])

    def summary(self) -> Dict[str, Any]:
        if not self.snapshots:
            return {"total_return": 0.0, "trades": 0}
        start = self.snapshots[0].total_value
        end = self.snapshots[-1].total_value
        total_return = (end - start) / start if start else 0.0
        return {"total_return": total_return, "trades": len(self.trades)}


@dataclass
class BacktestEngine:
    portfolio: Portfolio
    strategy: Any
    signals: Any
    risk_manager: RiskManager
    seed: int = 42

    def _set_seed(self) -> None:
        random.seed(self.seed)
        np.random.seed(self.seed)

    def _collect_timestamps(self, data: Dict[str, pd.DataFrame], start: datetime, end: datetime) -> List[datetime]:
        timestamps: set[datetime] = set()
        for df in data.values():
            for ts in pd.to_datetime(df["timestamp"]).dt.to_pydatetime():
                if start <= ts <= end:
                    timestamps.add(ts)
        return sorted(timestamps)

    async def run(
        self,
        start_date: datetime,
        end_date: datetime,
        markets: Dict[str, Market],
        historical_data: Dict[str, pd.DataFrame],
        warmup_steps: int = 0,
    ) -> BacktestResult:
        self._set_seed()
        snapshots: List[PortfolioSnapshot] = []
        trades: List[Trade] = []
        signals_out: List[Signal] = []
        risk_decisions: List[Dict[str, Any]] = []

        timestamps = self._collect_timestamps(historical_data, start_date, end_date)
        for idx, ts in enumerate(timestamps):
            prices: Dict[str, float] = {}
            for market_id, df in historical_data.items():
                row = df[pd.to_datetime(df["timestamp"]) == ts]
                if row.empty:
                    continue
                price = float(row.iloc[0]["price"])
                prices[market_id] = price

                # resolution
                if "resolved" in row.columns and row.iloc[0]["resolved"] is True:
                    winning = row.iloc[0].get("winning_token_id", market_id)
                    self.portfolio.resolve_market(market_id, winning)

            self.portfolio.mark_to_market(prices)

            if idx < warmup_steps:
                snapshots.append(self.portfolio.get_snapshot())
                continue

            for market_id, market in markets.items():
                if market_id not in prices:
                    continue
                context = {"market_price": prices[market_id]}
                signal: Signal = await self.signals.aggregate(market, context)
                signals_out.append(signal)
                decision: TradeDecision | None = self.strategy.evaluate(signal, self.portfolio, market)
                if decision is None or decision.action == "HOLD":
                    continue

                allowed, reason = self.risk_manager.check(decision, self.portfolio)
                risk_decisions.append({"market_id": market_id, "allowed": allowed, "reason": reason})
                if not allowed:
                    continue

                if decision.action == "BUY" and self.portfolio.cash <= 0:
                    continue

                # Execute trade at market price
                price = prices[market_id]
                size_shares = decision.size / price
                trade = Trade(
                    id=f"trade_{market_id}_{ts.timestamp()}",
                    order_id="",
                    market_id=market_id,
                    side="BUY" if decision.action == "BUY" else "SELL",
                    price=price,
                    size=size_shares,
                    fee=0.0,
                    timestamp=ts.replace(tzinfo=timezone.utc),
                )
                self.portfolio.update_from_trade(trade)
                trades.append(trade)

            # stop-loss checks
            for forced in self.risk_manager.check_stop_losses(self.portfolio):
                price = prices.get(forced.token_id)
                if price is None:
                    continue
                size_shares = forced.size
                trade = Trade(
                    id=f"stop_{forced.token_id}_{ts.timestamp()}",
                    order_id="",
                    market_id=forced.token_id,
                    side="SELL",
                    price=price,
                    size=size_shares,
                    fee=0.0,
                    timestamp=ts.replace(tzinfo=timezone.utc),
                )
                self.portfolio.update_from_trade(trade)
                trades.append(trade)

            snapshots.append(self.portfolio.get_snapshot())

        return BacktestResult(snapshots=snapshots, trades=trades, signals=signals_out, risk_decisions=risk_decisions)
