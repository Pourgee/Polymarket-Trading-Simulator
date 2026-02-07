"""News/NLP-based signal generator."""

from __future__ import annotations

import asyncio
import logging
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

from polymarket_sim.config import Config
from polymarket_sim.data.collectors.rate_limiter import RateLimiter
from polymarket_sim.data.models import Market, Signal
from polymarket_sim.signals.base import SignalGenerator

logger = logging.getLogger(__name__)


@dataclass
class NewsSignalGenerator(SignalGenerator):
    """Generate signals from news text or LLM probability estimation."""

    config: Config
    edge_threshold: float = 0.05
    rate_limit_per_minute: int = 30

    def __post_init__(self) -> None:
        self.name = "news"
        self._limiter = RateLimiter(rate_per_minute=self.rate_limit_per_minute)
        self._client = httpx.AsyncClient(timeout=30)

    async def generate(self, market: Market, context: dict) -> Optional[Signal]:
        news_text = context.get("news")
        if not news_text:
            return None

        estimated_prob = None
        if self.config.llm.endpoint and self.config.llm.api_key:
            await self._limiter.acquire()
            estimated_prob = await self._call_llm(market.question, news_text)
        else:
            estimated_prob = self._heuristic_probability(news_text)

        market_price = float(context.get("market_price", 0.5))
        edge = estimated_prob - market_price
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
            metadata={"edge": edge, "estimated_prob": estimated_prob, "market_price": market_price},
        )

    async def _call_llm(self, question: str, news_text: str) -> float:
        payload = {
            "model": "gpt-4.1-mini",
            "messages": [
                {
                    "role": "system",
                    "content": "Estimate probability (0-1) of the event occurring.",
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\nNews: {news_text}\nReturn a single number between 0 and 1.",
                },
            ],
        }
        headers = {"Authorization": f"Bearer {self.config.llm.api_key}"}
        response = await self._client.post(self.config.llm.endpoint, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        return float(content)

    def _heuristic_probability(self, news_text: str) -> float:
        positive = ["increase", "lead", "win", "up", "surge", "ahead"]
        negative = ["decrease", "lose", "down", "drop", "behind"]
        score = 0
        text = news_text.lower()
        for word in positive:
            if word in text:
                score += 1
        for word in negative:
            if word in text:
                score -= 1
        prob = 0.5 + (0.05 * score)
        return max(0.0, min(1.0, prob))

    def confidence_calibration(self, historical_signals: list[Signal]) -> float:
        if not historical_signals:
            return 0.0
        return float(sum(s.confidence for s in historical_signals) / len(historical_signals))

    async def close(self) -> None:
        await self._client.aclose()
