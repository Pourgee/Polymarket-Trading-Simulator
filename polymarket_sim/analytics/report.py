"""HTML report generation."""

from __future__ import annotations

from pathlib import Path

from polymarket_sim.analytics.metrics import PerformanceMetrics
from polymarket_sim.analytics.visualizer import Visualizer
from polymarket_sim.simulator.backtest_engine import BacktestResult


class ReportGenerator:
    """Generate HTML performance report with embedded charts."""

    def generate(self, result: BacktestResult, output_path: str) -> None:
        metrics = PerformanceMetrics().calculate(result)
        viz = Visualizer()
        equity = viz.to_base64(viz.equity_curve(result))
        returns = viz.to_base64(viz.returns_distribution(result))
        drawdown = viz.to_base64(viz.drawdown_chart(result))

        html = f"""
<html>
<head><title>Backtest Report</title></head>
<body>
<h1>Executive Summary</h1>
<pre>{metrics}</pre>
<h2>Equity Curve</h2>
<img src="data:image/png;base64,{equity}" />
<h2>Returns Distribution</h2>
<img src="data:image/png;base64,{returns}" />
<h2>Drawdown</h2>
<img src="data:image/png;base64,{drawdown}" />
</body>
</html>
"""
        Path(output_path).write_text(html)
