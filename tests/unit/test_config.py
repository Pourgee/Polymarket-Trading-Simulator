from pathlib import Path

import pytest

from polymarket_sim.config import Config
from polymarket_sim.exceptions import ConfigurationError


def test_config_loads_defaults():
    config = Config()
    assert config.clob_url.startswith("https://")
    assert config.rate_limits.market_data_per_hour == 1000


def test_config_overrides_values():
    overrides = {"strategy_defaults": {"min_edge": 0.1}}
    config = Config(overrides=overrides)
    assert config.strategy_defaults.min_edge == 0.1


def test_config_invalid_yaml_raises(tmp_path: Path):
    bad_path = tmp_path / "settings.yaml"
    bad_path.write_text("api: [bad_yaml")
    with pytest.raises(ConfigurationError):
        Config(path=bad_path)
