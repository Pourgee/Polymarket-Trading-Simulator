"""Custom exception hierarchy for Polymarket simulator."""

from __future__ import annotations


class PolymarketSimError(Exception):
    """Base exception for all simulator errors."""


class ConfigurationError(PolymarketSimError):
    """Raised when configuration is invalid or missing."""


class DataModelError(PolymarketSimError):
    """Raised when data model validation fails outside Pydantic context."""


class PolymarketAPIError(PolymarketSimError):
    """Base API error for Polymarket interactions."""

    def __init__(self, status_code: int, message: str, endpoint: str) -> None:
        self.status_code = status_code
        self.endpoint = endpoint
        super().__init__(f"[{status_code}] {endpoint}: {message}")


class RateLimitError(PolymarketAPIError):
    """Raised on API rate limit responses."""


class AuthenticationError(PolymarketAPIError):
    """Raised on authentication failures."""


class MarketNotFoundError(PolymarketAPIError):
    """Raised when a market is not found."""


class DataFetchError(PolymarketSimError):
    """Raised when data fetching fails."""


class SignalGenerationError(PolymarketSimError):
    """Raised when signal generation fails."""


class StrategyError(PolymarketSimError):
    """Raised when strategy evaluation fails."""


class RiskError(PolymarketSimError):
    """Raised when risk checks fail or invalidate actions."""


class ExecutionError(PolymarketSimError):
    """Raised when trade execution fails."""


class BacktestError(PolymarketSimError):
    """Raised when backtest execution fails."""


class AnalyticsError(PolymarketSimError):
    """Raised when analytics computation fails."""
