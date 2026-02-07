import pytest

from polymarket_sim.data.storage.database import Database


@pytest.mark.asyncio
async def test_insert_and_query(tmp_path):
    db = Database(path=str(tmp_path / "db.duckdb"))
    await db.insert_markets(
        [{"condition_id": "c1", "question": "Q", "active": True, "volume": 10.0, "liquidity": 5.0, "end_date": "2025-01-01"}]
    )
    df = await db.query("SELECT * FROM markets")
    assert len(df) == 1

    await db.insert_price_history(
        [{"market_id": "m1", "timestamp": "2025-01-01", "price": 0.5, "volume": 1.0}]
    )
    df2 = await db.query("SELECT * FROM price_history")
    assert len(df2) == 1
