"""Signal generator base interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from polymarket_sim.data.models import Market, Signal


class SignalGenerator(ABC):
    """Base class for signal generators."""

    name: str

    @abstractmethod
    async def generate(self, market: Market, context: dict) -> Optional[Signal]:
        """Generate a signal for a market."""

    @abstractmethod
    def confidence_calibration(self, historical_signals: list[Signal]) -> float:
        """Calibrate confidence from historical signals."""
