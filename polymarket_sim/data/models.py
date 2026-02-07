"""Pydantic data models for Polymarket simulator."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Market(BaseModel):
    model_config = ConfigDict(extra="forbid")

    condition_id: str
    question: str
    outcomes: List[str]
    token_ids: List[str]
    active: bool
    volume: float = Field(ge=0)
    liquidity: float = Field(ge=0)
    end_date: datetime
    tags: List[str] = Field(default_factory=list)

    @field_validator("outcomes", "token_ids")
    @classmethod
    def _non_empty_list(cls, value: List[str]) -> List[str]:
        if not value:
            raise ValueError("list must not be empty")
        return value


class OrderBookLevel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    price: float = Field(gt=0)
    size: float = Field(ge=0)


class OrderBook(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bids: List[OrderBookLevel] = Field(default_factory=list)
    asks: List[OrderBookLevel] = Field(default_factory=list)
    spread: Optional[float] = None
    midpoint: Optional[float] = None

    @model_validator(mode="after")
    def _compute_spread_midpoint(self) -> "OrderBook":
        if self.bids and self.asks:
            best_bid = max(self.bids, key=lambda x: x.price).price
            best_ask = min(self.asks, key=lambda x: x.price).price
            if self.spread is None:
                self.spread = max(best_ask - best_bid, 0.0)
            if self.midpoint is None:
                self.midpoint = (best_ask + best_bid) / 2
        return self


class PricePoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    price: float = Field(ge=0, le=1)
    volume: float = Field(ge=0)


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    market_id: str
    token_id: str
    side: Literal["BUY", "SELL"]
    price: float = Field(gt=0, le=1)
    size: float = Field(gt=0)
    order_type: Literal["GTC", "FOK", "FAK"]
    status: Literal["PENDING", "SUBMITTED", "PARTIALLY_FILLED", "FILLED", "CANCELLED", "EXPIRED"]
    created_at: datetime


class Trade(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    order_id: str
    market_id: str
    side: Literal["BUY", "SELL"]
    price: float = Field(gt=0, le=1)
    size: float = Field(gt=0)
    fee: float = Field(ge=0)
    timestamp: datetime


class Position(BaseModel):
    model_config = ConfigDict(extra="forbid")

    market_id: str
    token_id: str
    side: Literal["LONG", "SHORT"]
    size: float = Field(ge=0)
    avg_entry_price: float = Field(ge=0, le=1)
    current_price: float = Field(ge=0, le=1)
    unrealized_pnl: float


class Signal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    market_id: str
    direction: Literal["LONG", "SHORT", "NEUTRAL"]
    strength: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    timestamp: datetime
    metadata: Dict[str, object] = Field(default_factory=dict)


class PortfolioSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    cash: float
    positions: List[Position] = Field(default_factory=list)
    total_value: float
    unrealized_pnl: float
    realized_pnl: float
