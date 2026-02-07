"""Order lifecycle management."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List

from polymarket_sim.data.models import Order, Trade


@dataclass
class OrderEvent:
    order_id: str
    status: str
    timestamp: datetime


@dataclass
class OrderManager:
    orders: Dict[str, Order] = field(default_factory=dict)
    events: List[OrderEvent] = field(default_factory=list)
    fills: Dict[str, List[Trade]] = field(default_factory=dict)

    def submit(self, order: Order) -> None:
        order.status = "SUBMITTED"
        self.orders[order.id] = order
        self._log(order)

    def update_status(self, order_id: str, status: str) -> None:
        order = self.orders[order_id]
        order.status = status
        self._log(order)

    def record_fill(self, trade: Trade) -> None:
        self.fills.setdefault(trade.order_id, []).append(trade)

    def get_open_orders(self, market_id: str) -> List[Order]:
        return [o for o in self.orders.values() if o.market_id == market_id and o.status in {"SUBMITTED", "PARTIALLY_FILLED"}]

    def _log(self, order: Order) -> None:
        self.events.append(OrderEvent(order_id=order.id, status=order.status, timestamp=datetime.now(tz=timezone.utc)))
