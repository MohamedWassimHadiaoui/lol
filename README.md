### KuCoin Futures RL Trading Bot

Minimal scaffold for a self-learning trading bot with strategy selection, paper/live execution, and RL components.

### Quickstart

1) Copy environment template and edit credentials:
```bash
cp .env.example .env
```

2) Install dependencies (base):
```bash
python3 -m pip install .
```

3) Run in paper mode via CLI:
```bash
bot run --paper true --symbol BTC/USDT:USDT --timeframe 1m
```

### Project layout
```text
bot/
  exchange/      # KuCoin ccxt client and brokers (real/paper)
  data/          # OHLCV fetch + indicators
  strategies/    # scalping, breakout, momentum reversal, fibonacci + selector
  risk/          # position sizing + risk manager (SL/TP/trailing helpers)
  rl/            # Gym env + DQN agent (optional extras)
  execution/     # execution engine tying things together
  utils/         # config, logging, trade logging
scripts/
  run.py         # simple loop runner
```

### Notes
- Base install omits RL-heavy deps. To add later, install extras:
```bash
python3 -m pip install .[rl]
```

- Use KuCoin sandbox API keys for testing. Set `KUCOIN_SANDBOX=true` in `.env`.