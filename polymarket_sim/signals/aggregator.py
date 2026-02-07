"""Signal aggregation with weighting, TTL, and decay."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.base import SignalGenerator


@dataclass
class SignalAggregator:
    """Combine multiple signals with weights and lifecycle rules."""

    min_confidence: float = 0.3
    ttl_minutes: int = 60
    decay_lambda: float = math.log(2) / 60.0  # half-life 60 min

    generators: List[SignalGenerator] = field(default_factory=list)
    weights: Dict[str, float] = field(default_factory=dict)
    history: Dict[str, List[Signal]] = field(default_factory=dict)

    def add_generator(self, generator: SignalGenerator, weight: float) -> None:
        self.generators.append(generator)
        self.weights[generator.name] = weight

    async def aggregate(self, market: Market, context: dict) -> Signal:
        signals: List[Signal] = []
        for gen in self.generators:
            sig = await gen.generate(market, context)
            if sig:
                signals.append(sig)
                self.history.setdefault(market.condition_id, []).append(sig)

        valid = [self._apply_lifecycle(market, s, context) for s in signals]
        valid = [s for s in valid if s]

        if not valid:
            return self._neutral_signal(market)

        total_weight = sum(self.weights.get(s.source, 1.0) for s in valid) or 1.0
        direction_score = 0.0
        confidence = 0.0
        strength = 0.0
        edge_sum = 0.0
        edge_weight = 0.0

        for s in valid:
            weight = self.weights.get(s.source, 1.0)
            dir_val = 0.0
            if s.direction == "LONG":
                dir_val = 1.0
            elif s.direction == "SHORT":
                dir_val = -1.0
            direction_score += dir_val * weight
            confidence += s.confidence * weight
            strength += s.strength * weight
            edge = s.metadata.get("edge")
            if edge is not None:
                edge_sum += float(edge) * weight
                edge_weight += weight

        direction_score /= total_weight
        confidence /= total_weight
        strength /= total_weight

        # conflict reduction
        if abs(direction_score) < 0.2:
            confidence *= 0.5

        if confidence < self.min_confidence:
            return self._neutral_signal(market)

        direction = "LONG" if direction_score > 0 else "SHORT"

        metadata = {"direction_score": direction_score}
        if edge_weight > 0:
            metadata["edge"] = edge_sum / edge_weight
            metadata["market_price"] = context.get("market_price")

        return Signal(
            source="aggregator",
            market_id=market.condition_id,
            direction=direction,
            strength=min(1.0, max(0.0, strength)),
            confidence=min(1.0, max(0.0, confidence)),
            timestamp=datetime.now(tz=timezone.utc),
            metadata=metadata,
        )

    def _apply_lifecycle(self, market: Market, signal: Signal, context: dict) -> Optional[Signal]:
        # TTL check
        age = datetime.now(tz=timezone.utc) - signal.timestamp
        if age > timedelta(minutes=self.ttl_minutes):
            return None

        # Edge staleness check
        base_price = float(signal.metadata.get("market_price", context.get("market_price", 0.5)))
        market_price = float(context.get("market_price", base_price))
        edge = signal.metadata.get("edge")
        if edge is None:
            estimated = signal.metadata.get("estimated_prob")
            if estimated is not None:
                edge = float(estimated) - base_price
        if edge is not None:
            moved = abs((market_price - base_price))
            if moved >= abs(edge) - 1e-9:
                return None

        # time decay
        age_minutes = max(age.total_seconds() / 60.0, 0.0)
        decay = math.exp(-self.decay_lambda * age_minutes)
        signal.confidence = min(1.0, max(0.0, signal.confidence * decay))
        return signal

    def _neutral_signal(self, market: Market) -> Signal:
        return Signal(
            source="aggregator",
            market_id=market.condition_id,
            direction="NEUTRAL",
            strength=0.0,
            confidence=0.0,
            timestamp=datetime.now(tz=timezone.utc),
            metadata={},
        )
