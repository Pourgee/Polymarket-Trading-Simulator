import pytest

from polymarket_sim.exceptions import (
    AuthenticationError,
    MarketNotFoundError,
    PolymarketAPIError,
    RateLimitError,
)


def test_api_error_attributes():
    err = PolymarketAPIError(404, "not found", "/markets")
    assert err.status_code == 404
    assert err.endpoint == "/markets"
    assert "[404] /markets" in str(err)


def test_rate_limit_error_is_api_error():
    err = RateLimitError(429, "too many", "/price")
    assert isinstance(err, PolymarketAPIError)


def test_authentication_error_is_api_error():
    err = AuthenticationError(401, "unauthorized", "/orders")
    assert isinstance(err, PolymarketAPIError)


def test_market_not_found_error_is_api_error():
    err = MarketNotFoundError(404, "missing", "/markets/1")
    assert isinstance(err, PolymarketAPIError)
