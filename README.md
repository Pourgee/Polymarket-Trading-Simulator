# Polymarket Signal-Based Trading Simulator

## Setup

```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
PIP_USE_PEP517=0 pip install -e .
```

## Configuration

Edit `config/settings.yaml` for API endpoints, rate limits, and strategy defaults.

## Backtesting

```bash
python scripts/run_backtest.py \
  --start 2024-01-01 \
  --end 2024-12-31 \
  --markets "m1" \
  --strategy signal_strategy \
  --initial-capital 10000 \
  --output results/backtest_001.json
```

## Paper Trading

```bash
python scripts/paper_trade.py \
  --markets "m1" \
  --strategy signal_strategy \
  --capital 10000 \
  --duration 24 \
  --log-file logs/paper_trade.log
```

## Live Trading (Skeleton Only)

Live trading methods are guarded and will raise `NotImplementedError` until manually reviewed.

## Health Check

```bash
python scripts/health_check.py
```
