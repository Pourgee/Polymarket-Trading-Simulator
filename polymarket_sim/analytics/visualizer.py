"""Visualization utilities for backtest results."""

from __future__ import annotations

import base64
from io import BytesIO
from typing import Dict

import matplotlib.pyplot as plt
import pandas as pd

from polymarket_sim.simulator.backtest_engine import BacktestResult


class Visualizer:
    """Render charts for backtest results."""

    def equity_curve(self, result: BacktestResult) -> plt.Figure:
        df = result.to_dataframe()
        fig, ax = plt.subplots()
        ax.plot(df["timestamp"], df["total_value"], label="Equity")
        ax.set_title("Equity Curve")
        ax.legend()
        return fig

    def returns_distribution(self, result: BacktestResult) -> plt.Figure:
        df = result.to_dataframe()
        returns = df["total_value"].pct_change().fillna(0)
        fig, ax = plt.subplots()
        ax.hist(returns, bins=20)
        ax.set_title("Returns Distribution")
        return fig

    def drawdown_chart(self, result: BacktestResult) -> plt.Figure:
        df = result.to_dataframe()
        values = df["total_value"].values
        peak = values[0]
        drawdowns = []
        for v in values:
            peak = max(peak, v)
            drawdowns.append((peak - v) / peak if peak else 0.0)
        fig, ax = plt.subplots()
        ax.plot(df["timestamp"], drawdowns)
        ax.set_title("Drawdown")
        return fig

    def to_base64(self, fig: plt.Figure) -> str:
        buf = BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight")
        plt.close(fig)
        return base64.b64encode(buf.getvalue()).decode("utf-8")
