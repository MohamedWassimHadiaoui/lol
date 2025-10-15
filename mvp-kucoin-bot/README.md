# MVP KuCoin Futures Trading Bot

A minimal viable trading bot for KuCoin Futures with AI-driven decision making.

## Features

- **Multi-Strategy**: Scalping (MA crossover), Breakout (20-bar range), Momentum Reversal (RSI14)
- **Reinforcement Learning**: Tiny DQN agent with epsilon-greedy exploration
- **Risk Management**: Fixed-fractional sizing, stop-loss/take-profit, optional trailing stops
- **Trading Modes**: Paper trading (default) and Live trading
- **Web Dashboard**: Real-time monitoring with charts and trade history

## Setup

1. **Clone and navigate to the project:**
   ```bash
   cd mvp-kucoin-bot
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your KuCoin API credentials (only needed for live trading)
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python -m app.main
   ```

5. **Open dashboard:**
   - Navigate to http://localhost:8050
   - Click "Start" to begin paper trading
   - Monitor charts, positions, and trade history

## Configuration

The bot uses these key settings (configurable in `.env`):

- `TOP_N=10`: Number of top USDT futures pairs to trade
- `RISK_PER_TRADE=0.02`: Risk 2% of equity per trade
- `STOP_LOSS_PCT=0.02`: 2% stop loss
- `TAKE_PROFIT_PCT=0.04`: 4% take profit
- `LIVE_TRADING=false`: Set to `true` for live trading (requires API keys)

## Safety Notes

- **High Risk**: Trading involves substantial risk of loss
- **Paper First**: Always test in paper mode before live trading
- **No Guarantees**: Past performance doesn't guarantee future results
- **API Keys**: Keep your KuCoin API credentials secure

## Default Behavior

- Scans top 10 USDT-margined futures pairs by volume
- Uses 1-minute timeframe with 300 bars of history
- Applies 2% risk per trade with 2% stop loss and 4% take profit
- Runs in paper trading mode by default
- Updates every 2 seconds via web dashboard

## File Structure

```
mvp-kucoin-bot/
├── README.md
├── .env.example
├── .env
├── requirements.txt
└── app/
    ├── __init__.py
    ├── main.py          # Main application entry point
    ├── config.py        # Configuration management
    ├── data.py          # Data fetching and management
    ├── strategies.py    # Trading strategies
    ├── risk.py          # Risk management
    ├── broker.py        # Paper and live brokers
    ├── rl.py            # Reinforcement learning agent
    ├── engine.py        # Trading engine
    └── ui.py            # Web dashboard
```