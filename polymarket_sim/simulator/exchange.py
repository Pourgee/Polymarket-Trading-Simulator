"""Simulated exchange with basic order book matching."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from polymarket_sim.data.models import Order, OrderBook, OrderBookLevel, Trade


@dataclass
class SimulatedExchange:
    """Simple CLOB simulator with price-time priority."""

    books: Dict[str, OrderBook] = field(default_factory=dict)

    def get_order_book(self, token_id: str) -> OrderBook:
        return self._ensure_book(token_id)

    def _ensure_book(self, token_id: str) -> OrderBook:
        if token_id not in self.books:
            self.books[token_id] = OrderBook()
        return self.books[token_id]

    def submit_order(self, order: Order) -> Optional[Trade]:
        book = self._ensure_book(order.token_id)
        remaining = order.size
        filled = 0.0
        fill_price = None

        if order.side == "BUY":
            book.asks.sort(key=lambda x: x.price)
            available = sum(level.size for level in book.asks if level.price <= order.price)
            if order.order_type == "FOK" and available < order.size:
                order.status = "CANCELLED"
                return None

            i = 0
            while i < len(book.asks) and remaining > 0:
                level = book.asks[i]
                if level.price > order.price:
                    break
                trade_size = min(remaining, level.size)
                remaining -= trade_size
                level.size -= trade_size
                filled += trade_size
                fill_price = level.price
                if level.size <= 0:
                    book.asks.pop(i)
                else:
                    i += 1

        else:  # SELL
            book.bids.sort(key=lambda x: x.price, reverse=True)
            available = sum(level.size for level in book.bids if level.price >= order.price)
            if order.order_type == "FOK" and available < order.size:
                order.status = "CANCELLED"
                return None

            i = 0
            while i < len(book.bids) and remaining > 0:
                level = book.bids[i]
                if level.price < order.price:
                    break
                trade_size = min(remaining, level.size)
                remaining -= trade_size
                level.size -= trade_size
                filled += trade_size
                fill_price = level.price
                if level.size <= 0:
                    book.bids.pop(i)
                else:
                    i += 1

        if filled == 0:
            if order.order_type == "GTC":
                self._add_to_book(order)
                order.status = "SUBMITTED"
            return None

        if remaining > 0 and order.order_type == "GTC":
            # place remainder on book
            order.size = remaining
            self._add_to_book(order)
            order.status = "PARTIALLY_FILLED"
        elif remaining > 0 and order.order_type == "FAK":
            order.status = "PARTIALLY_FILLED"
        else:
            order.status = "FILLED"

        return Trade(
            id=f"trade_{order.id}",
            order_id=order.id,
            market_id=order.market_id,
            side=order.side,
            price=float(fill_price or order.price),
            size=filled,
            fee=0.0,
            timestamp=datetime.now(tz=timezone.utc),
        )

    def cancel_order(self, order_id: str) -> bool:
        # Order book only stores levels, so assume cancel success if called.
        return True

    def _add_to_book(self, order: Order) -> None:
        book = self._ensure_book(order.token_id)
        level = OrderBookLevel(price=order.price, size=order.size)
        if order.side == "BUY":
            book.bids.append(level)
        else:
            book.asks.append(level)
