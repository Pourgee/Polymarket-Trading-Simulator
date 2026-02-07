"""DuckDB storage layer."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Iterable, List, Optional

import duckdb
import pandas as pd


class Database:
    """DuckDB-backed storage for markets, prices, trades, and order books."""

    def __init__(self, path: str) -> None:
        self.path = path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        con = duckdb.connect(self.path)
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS markets (
                condition_id TEXT PRIMARY KEY,
                question TEXT,
                active BOOLEAN,
                volume DOUBLE,
                liquidity DOUBLE,
                end_date TIMESTAMP
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS price_history (
                market_id TEXT,
                timestamp TIMESTAMP,
                price DOUBLE,
                volume DOUBLE,
                PRIMARY KEY (market_id, timestamp)
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS order_book_snapshots (
                market_id TEXT,
                timestamp TIMESTAMP,
                bids JSON,
                asks JSON
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                trade_id TEXT PRIMARY KEY,
                order_id TEXT,
                market_id TEXT,
                side TEXT,
                price DOUBLE,
                size DOUBLE,
                fee DOUBLE,
                timestamp TIMESTAMP
            )
            """
        )
        con.close()

    async def insert_markets(self, rows: Iterable[dict]) -> None:
        df = pd.DataFrame(list(rows))
        if df.empty:
            return
        await asyncio.to_thread(self._insert_df, "markets", df)

    async def insert_price_history(self, rows: Iterable[dict]) -> None:
        df = pd.DataFrame(list(rows))
        if df.empty:
            return
        await asyncio.to_thread(self._insert_df, "price_history", df)

    async def insert_order_book_snapshot(self, rows: Iterable[dict]) -> None:
        df = pd.DataFrame(list(rows))
        if df.empty:
            return
        await asyncio.to_thread(self._insert_df, "order_book_snapshots", df)

    async def insert_trades(self, rows: Iterable[dict]) -> None:
        df = pd.DataFrame(list(rows))
        if df.empty:
            return
        await asyncio.to_thread(self._insert_df, "trades", df)

    def _insert_df(self, table: str, df: pd.DataFrame) -> None:
        con = duckdb.connect(self.path)
        con.execute(f"INSERT OR IGNORE INTO {table} SELECT * FROM df")
        con.close()

    async def query(self, sql: str, params: Optional[List[Any]] = None) -> pd.DataFrame:
        return await asyncio.to_thread(self._query_sync, sql, params)

    def _query_sync(self, sql: str, params: Optional[List[Any]]) -> pd.DataFrame:
        con = duckdb.connect(self.path)
        df = con.execute(sql, params or []).df()
        con.close()
        return df
