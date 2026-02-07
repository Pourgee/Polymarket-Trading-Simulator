"""Configuration loader and validator."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError

from polymarket_sim.exceptions import ConfigurationError


class BackoffSettings(BaseModel):
    initial: int = Field(default=1, ge=1)
    max: int = Field(default=60, ge=1)


class RateLimitSettings(BaseModel):
    market_data_per_hour: int = Field(default=1000, ge=1)
    trading_per_minute: int = Field(default=60, ge=1)
    general_per_minute: int = Field(default=100, ge=1)
    backoff_seconds: BackoffSettings = Field(default_factory=BackoffSettings)


class ApiSettings(BaseModel):
    clob_url: str
    gamma_url: str
    ws_market_url: str
    ws_user_url: str


class StorageSettings(BaseModel):
    duckdb_path: str


class StrategyDefaults(BaseModel):
    min_edge: float = Field(default=0.05, ge=0.0, le=1.0)
    min_confidence: float = Field(default=0.4, ge=0.0, le=1.0)
    min_liquidity: float = Field(default=1000.0, ge=0.0)
    min_time_to_resolution_hours: int = Field(default=24, ge=0)
    order_type: str = Field(default="GTC")


class RiskSettings(BaseModel):
    per_market_exposure: float = Field(default=0.05, ge=0.0, le=1.0)
    total_exposure: float = Field(default=0.40, ge=0.0, le=1.0)
    daily_loss_limit: float = Field(default=0.03, ge=0.0, le=1.0)
    stop_loss: float = Field(default=0.15, ge=0.0, le=1.0)
    circuit_breaker: float = Field(default=0.05, ge=0.0, le=1.0)


class LlmSettings(BaseModel):
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    calls_per_minute: int = Field(default=30, ge=1)


class Settings(BaseModel):
    api: ApiSettings
    rate_limits: RateLimitSettings
    storage: StorageSettings
    strategy_defaults: StrategyDefaults
    risk_management: RiskSettings
    llm: LlmSettings = Field(default_factory=LlmSettings)


@dataclass
class Config:
    """Config loader that validates settings.yaml and applies overrides."""

    path: Optional[Path] = None
    overrides: Optional[Dict[str, Any]] = None

    def __post_init__(self) -> None:
        settings = self._load_settings()
        object.__setattr__(self, "_settings", settings)

    def _load_settings(self) -> Settings:
        settings_path = self.path or Path(__file__).resolve().parents[2] / "config" / "settings.yaml"
        if not settings_path.exists():
            raise ConfigurationError(f"Settings file not found at {settings_path}")

        try:
            data = yaml.safe_load(settings_path.read_text()) or {}
        except yaml.YAMLError as exc:
            raise ConfigurationError(f"Invalid YAML in {settings_path}: {exc}") from exc

        if self.overrides:
            data = self._deep_merge(data, self.overrides)

        try:
            return Settings.model_validate(data)
        except ValidationError as exc:
            raise ConfigurationError(f"Settings validation failed: {exc}") from exc

    @staticmethod
    def _deep_merge(base: Dict[str, Any], overrides: Dict[str, Any]) -> Dict[str, Any]:
        result = dict(base)
        for key, value in overrides.items():
            if isinstance(value, dict) and isinstance(result.get(key), dict):
                result[key] = Config._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def __getattr__(self, item: str) -> Any:
        return getattr(self._settings, item)

    def to_dict(self) -> Dict[str, Any]:
        return self._settings.model_dump()

    @property
    def clob_url(self) -> str:
        return self._settings.api.clob_url

    @property
    def gamma_url(self) -> str:
        return self._settings.api.gamma_url

    @property
    def ws_market_url(self) -> str:
        return self._settings.api.ws_market_url

    @property
    def ws_user_url(self) -> str:
        return self._settings.api.ws_user_url
