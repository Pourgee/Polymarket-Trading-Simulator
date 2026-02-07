import json

import pytest

from polymarket_sim.data.collectors.websocket_feed import WebsocketFeed


@pytest.mark.asyncio
async def test_websocket_callbacks():
    feed = WebsocketFeed()
    seen = {"price": 0, "book": 0}

    async def on_price(token_id, point):
        assert token_id == "t1"
        assert point.price == 0.55
        seen["price"] += 1

    async def on_book(token_id, book):
        assert token_id == "t1"
        assert book.midpoint == pytest.approx(0.55)
        seen["book"] += 1

    feed.on_price_update(on_price)
    feed.on_book_update(on_book)

    price_msg = json.dumps({"token_id": "t1", "price": 0.55, "timestamp": 1700000000, "volume": 10})
    book_msg = json.dumps({"token_id": "t1", "bids": [[0.5, 1]], "asks": [[0.6, 1]]})

    await feed._handle_message(price_msg)
    await feed._handle_message(book_msg)

    assert seen["price"] == 1
    assert seen["book"] == 1
