mvp-kucoin-bot — Minimal KuCoin Futures AI Trading Bot (MVP)

Safety-first, paper-trading by default. Simple strategies + tiny DQN, minimal UI.

Setup
- Copy env and edit:
  - cp .env.example .env
  - Fill KUCOIN keys only if enabling live trading (optional)
- Install deps:
  - pip install -r requirements.txt

Run
- python -m app.main
- Open http://localhost:8050
- Click Start to begin polling & paper trading.

Defaults
- Paper trading mode (LIVE_TRADING=false)
- Top 10 USDT-margined futures
- Timeframe: 1m, 300 bars
- Risk: 2% per trade, SL 2%, TP 4%
- Tiny DQN agent with epsilon-greedy

Enable Live Trading
- Set LIVE_TRADING=true in .env and provide KUCOIN_API_KEY, KUCOIN_API_SECRET, KUCOIN_API_PASSPHRASE
- Live trading is experimental; test thoroughly in paper first.

Notes
- High risk. No profit guarantees.
- REST polling with simple backoff; no websockets.
- Trade log is kept in memory and also appended to storage/trades.csv (paper mode).
