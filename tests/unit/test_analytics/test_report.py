from datetime import datetime, timezone

from polymarket_sim.analytics.report import ReportGenerator
from polymarket_sim.data.models import PortfolioSnapshot
from polymarket_sim.simulator.backtest_engine import BacktestResult


def test_report_generation(tmp_path):
    snapshots = [
        PortfolioSnapshot(timestamp=datetime.now(tz=timezone.utc), cash=100, positions=[], total_value=100, unrealized_pnl=0, realized_pnl=0),
        PortfolioSnapshot(timestamp=datetime.now(tz=timezone.utc), cash=110, positions=[], total_value=110, unrealized_pnl=0, realized_pnl=10),
    ]
    result = BacktestResult(snapshots=snapshots, trades=[], signals=[], risk_decisions=[])
    out = tmp_path / "report.html"
    ReportGenerator().generate(result, str(out))
    assert out.exists()
    assert out.stat().st_size > 100
