# MVP KuCoin Futures Bot

Minimal viable AI trading bot for KuCoin Futures with paper trading by default and a simple dashboard.

## Features
- Top-N USDT-margined futures scanning (default N=10)
- Strategies: 3/8 MA scalping, 20-bar breakout, RSI(14) reversal
- Tiny DQN agent (epsilon-greedy, replay buffer, target network)
- Risk: fixed-fractional position sizing, SL/TP, optional trailing stop
- Execution: Paper (default) and Live via env toggle
- UI: Dash dashboard with Start/Stop, symbol dropdown, chart, open position, recent trades

## Setup
1. Copy env and edit values:
```bash
cp .env.example .env
```
2. Install deps (prefer venv):
```bash
pip install -r requirements.txt
```
3. Run in PAPER mode:
```bash
python -m app.main
```
Open http://localhost:8050 and click Start.

## Live trading
- Set `LIVE_TRADING=true` and fill `KUCOIN_API_KEY`, `KUCOIN_API_SECRET`, `KUCOIN_API_PASSPHRASE` in `.env`.
- Safety-first defaults; no profit guarantees. Test in PAPER first.

## Notes
- Single timeframe 1m, 300 bars history
- Polling via REST, basic retry/backoff, small rate sleeps
- Trade log kept in memory and written to `storage/trades.csv` on stop
