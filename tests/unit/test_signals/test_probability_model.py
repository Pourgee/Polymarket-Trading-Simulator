from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from polymarket_sim.data.models import Market
from polymarket_sim.signals.probability_model import ProbabilityModelSignal


def _market():
    return Market(
        condition_id="m1",
        question="Will X happen?",
        outcomes=["YES", "NO"],
        token_ids=["t1", "t2"],
        active=True,
        volume=1000,
        liquidity=500,
        end_date=datetime.now(tz=timezone.utc),
        tags=[],
    )


def _training_data():
    return pd.DataFrame(
        {
            "momentum_1h": [0, 1, 0.5, -0.2, 0.3],
            "momentum_4h": [0, 1, 0.4, -0.1, 0.2],
            "momentum_24h": [0, 1, 0.3, -0.2, 0.1],
            "volume_trend": [0, 1, 0.2, -0.1, 0.05],
            "time_decay": [0.1, 0.2, 0.3, 0.4, 0.5],
            "mean_reversion": [0.1, -0.2, 0.1, 0.0, 0.2],
            "label": [0, 1, 1, 0, 1],
        }
    )


@pytest.mark.asyncio
async def test_probability_model_signal_edge():
    model = ProbabilityModelSignal(edge_threshold=0.05)
    model.train(_training_data())
    market = _market()
    signal = await model.generate(
        market,
        {"market_price": 0.6, "features": {"momentum_1h": 1, "momentum_4h": 1, "momentum_24h": 1}},
    )
    assert signal is not None
    assert signal.metadata["edge"] == pytest.approx(signal.metadata["estimated_prob"] - 0.6)
