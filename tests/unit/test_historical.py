from datetime import datetime, timezone

import pandas as pd
import pytest

from polymarket_sim.data.collectors.historical import HistoricalDataFetcher


class DummyClient:
    def __init__(self) -> None:
        self.calls = 0

    async def get_price_history(self, market_id: str, fidelity: str, interval: str = "max"):
        self.calls += 1
        return {
            "data": [
                [1700000000, 0.55, 10],
                [1700000060, 0.56, 12],
            ]
        }


@pytest.mark.asyncio
async def test_get_or_fetch_history_uses_cache(tmp_path):
    client = DummyClient()
    db_path = tmp_path / "hist.duckdb"
    fetcher = HistoricalDataFetcher(client=client, db_path=str(db_path))

    df1 = await fetcher.get_or_fetch_history("m1", "1m")
    assert len(df1) == 2
    df2 = await fetcher.get_or_fetch_history("m1", "1m")
    assert len(df2) == 2
    assert client.calls == 1


@pytest.mark.asyncio
async def test_date_filtering(tmp_path):
    client = DummyClient()
    db_path = tmp_path / "hist.duckdb"
    fetcher = HistoricalDataFetcher(client=client, db_path=str(db_path))

    start = datetime.fromtimestamp(1700000030, tz=timezone.utc)
    df = await fetcher.get_or_fetch_history("m1", "1m", start_date=start)
    assert len(df) == 1
