from datetime import datetime, timezone

import pytest

from polymarket_sim.analytics.metrics import PerformanceMetrics
from polymarket_sim.data.models import PortfolioSnapshot
from polymarket_sim.simulator.backtest_engine import BacktestResult


def test_metrics_basic():
    snapshots = [
        PortfolioSnapshot(timestamp=datetime.now(tz=timezone.utc), cash=100, positions=[], total_value=100, unrealized_pnl=0, realized_pnl=0),
        PortfolioSnapshot(timestamp=datetime.now(tz=timezone.utc), cash=110, positions=[], total_value=110, unrealized_pnl=0, realized_pnl=10),
    ]
    result = BacktestResult(snapshots=snapshots, trades=[], signals=[], risk_decisions=[])
    metrics = PerformanceMetrics().calculate(result)
    assert metrics["total_return"] == pytest.approx(0.1)
