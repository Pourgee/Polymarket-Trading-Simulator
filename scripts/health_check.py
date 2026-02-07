#!/usr/bin/env python3
"""System health check script."""

from __future__ import annotations

import importlib

from polymarket_sim.config import Config
from polymarket_sim.data.storage.database import Database


def main() -> None:
    modules = [
        "polymarket_sim.data.collectors.clob_client",
        "polymarket_sim.data.collectors.gamma_client",
        "polymarket_sim.data.collectors.websocket_feed",
        "polymarket_sim.signals.aggregator",
        "polymarket_sim.strategy.signal_strategy",
        "polymarket_sim.simulator.backtest_engine",
    ]

    for m in modules:
        importlib.import_module(m)

    cfg = Config()
    Database(cfg.storage.duckdb_path)

    print("OK: system health check passed")


if __name__ == "__main__":
    main()
