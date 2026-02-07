"""Probability model based signal generator."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.base import SignalGenerator

logger = logging.getLogger(__name__)


@dataclass
class ProbabilityModelSignal(SignalGenerator):
    """Trainable probability model signal generator."""

    edge_threshold: float = 0.05

    def __post_init__(self) -> None:
        self.name = "probability_model"
        self._model: Optional[LogisticRegression] = None

    def train(self, historical_data: pd.DataFrame) -> None:
        features = historical_data[
            ["momentum_1h", "momentum_4h", "momentum_24h", "volume_trend", "time_decay", "mean_reversion"]
        ].to_numpy()
        target = historical_data["label"].to_numpy()
        self._model = LogisticRegression(max_iter=200)
        self._model.fit(features, target)

    def predict(self, market: Market, features: dict) -> float:
        if not self._model:
            raise ValueError("Model not trained")
        X = np.array(
            [[
                features.get("momentum_1h", 0),
                features.get("momentum_4h", 0),
                features.get("momentum_24h", 0),
                features.get("volume_trend", 0),
                features.get("time_decay", 0),
                features.get("mean_reversion", 0),
            ]]
        )
        prob = float(self._model.predict_proba(X)[0][1])
        return prob

    async def generate(self, market: Market, context: dict) -> Optional[Signal]:
        market_price = float(context.get("market_price", 0.5))
        estimated = self.predict(market, context.get("features", {}))
        edge = estimated - market_price
        if abs(edge) < self.edge_threshold:
            return None
        direction = "LONG" if edge > 0 else "SHORT"
        confidence = min(1.0, max(0.0, abs(edge)))
        strength = min(1.0, max(0.0, abs(edge)))
        return Signal(
            source=self.name,
            market_id=market.condition_id,
            direction=direction,
            strength=strength,
            confidence=confidence,
            timestamp=datetime.now(tz=timezone.utc),
            metadata={"edge": edge, "estimated_prob": estimated, "market_price": market_price},
        )

    def confidence_calibration(self, historical_signals: list[Signal]) -> float:
        if not historical_signals:
            return 0.0
        return float(sum(s.confidence for s in historical_signals) / len(historical_signals))
