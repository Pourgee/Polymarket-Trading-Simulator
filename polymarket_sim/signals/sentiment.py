"""Sentiment-based signal generator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.base import SignalGenerator


@dataclass
class SentimentSignal(SignalGenerator):
    """Heuristic sentiment signal based on volume, price, and book imbalance."""

    edge_threshold: float = 0.05

    def __post_init__(self) -> None:
        self.name = "sentiment"

    async def generate(self, market: Market, context: dict) -> Optional[Signal]:
        volume_change = float(context.get("volume_change", 0.0))
        price_velocity = float(context.get("price_velocity", 0.0))
        imbalance = float(context.get("book_imbalance", 0.0))

        sentiment = 0.0
        sentiment += 0.5 if volume_change > 0.1 else 0.0
        sentiment += 0.5 if price_velocity > 0.05 else 0.0
        sentiment += 0.5 if imbalance > 0.1 else 0.0
        sentiment -= 0.5 if price_velocity < -0.05 else 0.0
        sentiment -= 0.5 if imbalance < -0.1 else 0.0

        score = max(-1.0, min(1.0, sentiment / 1.5))
        if abs(score) < self.edge_threshold:
            return None

        direction = "LONG" if score > 0 else "SHORT"
        confidence = min(1.0, abs(score))
        strength = min(1.0, abs(score))

        return Signal(
            source=self.name,
            market_id=market.condition_id,
            direction=direction,
            strength=strength,
            confidence=confidence,
            timestamp=datetime.now(tz=timezone.utc),
            metadata={"sentiment": score},
        )

    def confidence_calibration(self, historical_signals: list[Signal]) -> float:
        if not historical_signals:
            return 0.0
        return float(sum(s.confidence for s in historical_signals) / len(historical_signals))
