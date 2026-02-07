"""Live trader skeleton (guarded)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from polymarket_sim.data.models import Market
from polymarket_sim.strategy.base import Strategy


@dataclass
class LiveTrader:
    """Non-functional live trader skeleton."""

    def start(self, markets: List[Market], strategy: Strategy) -> None:
        raise NotImplementedError(
            "Live trading requires manual review and testing. Remove this guard only after thorough paper trading validation."
        )
