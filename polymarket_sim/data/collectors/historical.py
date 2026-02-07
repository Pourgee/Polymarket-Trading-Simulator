"""Historical data fetching with DuckDB cache."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import duckdb
import pandas as pd

from polymarket_sim.config import Config
from polymarket_sim.data.collectors.clob_client import ClobClient


class HistoricalDataFetcher:
    """Fetches and caches historical price data."""

    def __init__(
        self,
        config: Optional[Config] = None,
        client: Optional[ClobClient] = None,
        db_path: Optional[str] = None,
    ) -> None:
        self.config = config or Config()
        self.client = client or ClobClient(self.config)
        self.db_path = db_path or self.config.storage.duckdb_path
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        con = duckdb.connect(self.db_path)
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS price_history (
                market_id TEXT,
                fidelity TEXT,
                timestamp TIMESTAMP,
                price DOUBLE,
                volume DOUBLE,
                PRIMARY KEY (market_id, fidelity, timestamp)
            )
            """
        )
        con.close()

    def _read_cache(
        self,
        market_id: str,
        fidelity: str,
        start_date: Optional[datetime],
        end_date: Optional[datetime],
    ) -> pd.DataFrame:
        if start_date and start_date.tzinfo:
            start_date = start_date.replace(tzinfo=None)
        if end_date and end_date.tzinfo:
            end_date = end_date.replace(tzinfo=None)
        con = duckdb.connect(self.db_path)
        query = "SELECT * FROM price_history WHERE market_id = ? AND fidelity = ?"
        params: List[Any] = [market_id, fidelity]
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        df = con.execute(query, params).df()
        con.close()
        return df

    def _write_cache(self, df: pd.DataFrame) -> None:
        if df.empty:
            return
        con = duckdb.connect(self.db_path)
        con.execute(
            """
            INSERT OR IGNORE INTO price_history (market_id, fidelity, timestamp, price, volume)
            SELECT market_id, fidelity, timestamp, price, volume FROM df
            """
        )
        con.close()

    async def get_or_fetch_history(
        self,
        market_id: str,
        fidelity: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> pd.DataFrame:
        cached = self._read_cache(market_id, fidelity, start_date, end_date)
        if not cached.empty:
            return cached

        data = await self.client.get_price_history(market_id, fidelity, interval="max")
        rows: List[Dict[str, Any]] = []
        for item in data.get("data", []):
            rows.append(
                {
                    "market_id": market_id,
                    "fidelity": fidelity,
                    "timestamp": pd.to_datetime(item[0], unit="s"),
                    "price": float(item[1]),
                    "volume": float(item[2]) if len(item) > 2 else 0.0,
                }
            )
        df = pd.DataFrame(rows)
        self._write_cache(df)
        if start_date or end_date:
            df = self._read_cache(market_id, fidelity, start_date, end_date)
        return df

    async def fetch_history_for_markets(self, market_ids: List[str], fidelity: str) -> List[pd.DataFrame]:
        semaphore = asyncio.Semaphore(5)

        async def _fetch(mid: str) -> pd.DataFrame:
            async with semaphore:
                return await self.get_or_fetch_history(mid, fidelity)

        tasks = [_fetch(mid) for mid in market_ids]
        return await asyncio.gather(*tasks)
