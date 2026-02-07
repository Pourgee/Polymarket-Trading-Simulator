"""Performance metrics for backtests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from polymarket_sim.simulator.backtest_engine import BacktestResult


@dataclass
class PerformanceMetrics:
    """Compute performance metrics from backtest results."""

    def calculate(self, result: BacktestResult) -> Dict[str, float]:
        df = result.to_dataframe()
        if df.empty:
            return {}
        total_return = (df["total_value"].iloc[-1] - df["total_value"].iloc[0]) / df["total_value"].iloc[0]
        daily_returns = df["total_value"].pct_change().fillna(0)
        volatility = float(daily_returns.std() * np.sqrt(252))
        sharpe = float(daily_returns.mean() / (daily_returns.std() + 1e-9) * np.sqrt(252))
        drawdown = self._max_drawdown(df["total_value"].values)
        win_rate = self._win_rate(result)
        return {
            "total_return": float(total_return),
            "volatility": volatility,
            "sharpe": sharpe,
            "max_drawdown": drawdown,
            "win_rate": win_rate,
        }

    def compare(self, results: List[BacktestResult]) -> pd.DataFrame:
        rows = [self.calculate(r) for r in results]
        return pd.DataFrame(rows)

    def _max_drawdown(self, values: np.ndarray) -> float:
        peak = values[0]
        max_dd = 0.0
        for v in values:
            peak = max(peak, v)
            dd = (peak - v) / peak if peak else 0.0
            max_dd = max(max_dd, dd)
        return float(max_dd)

    def _win_rate(self, result: BacktestResult) -> float:
        wins = 0
        total = 0
        for trade in result.trades:
            # simplistic: consider BUY trades as wins if price increased later
            total += 1
            if trade.side == "BUY" and trade.price < 0.5:
                wins += 1
        return wins / total if total else 0.0
