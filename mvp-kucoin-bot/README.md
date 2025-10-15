# KuCoin Futures AI Trading Bot MVP

A minimal viable AI trading bot for KuCoin Futures with reinforcement learning, multiple strategies, and web dashboard.

## Features

- **Multi-Strategy Trading**: Scalping (MA crossover), Breakout (20-bar range), Momentum Reversal (RSI14)
- **Reinforcement Learning**: Tiny DQN agent with epsilon-greedy exploration
- **Risk Management**: Fixed-fractional sizing, stop-loss, take-profit, optional trailing stops
- **Paper & Live Trading**: Toggle between paper and live trading modes
- **Web Dashboard**: Real-time monitoring with charts and trade history

## Quick Start

1. **Setup Environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your KuCoin API credentials (for live trading)
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Bot**:
   ```bash
   cd mvp-kucoin-bot
   python3 -m app.main
   ```
   
   Or run directly:
   ```bash
   cd mvp-kucoin-bot/app
   python3 main.py
   ```

4. **Access Dashboard**: Open http://localhost:8052 (or the port shown in the logs)

5. **Test the System**: Run the test script to verify everything works:
   ```bash
   python3 test_system.py
   ```

## Configuration

Edit `.env` file to configure:

- `LIVE_TRADING=false` - Set to `true` for live trading (requires valid API keys)
- `TOP_N=10` - Number of top USDT futures pairs to trade
- `RISK_PER_TRADE=0.02` - Risk 2% of equity per trade
- `STOP_LOSS_PCT=0.02` - 2% stop loss
- `TAKE_PROFIT_PCT=0.04` - 4% take profit

## Safety Notes

- **DEFAULTS TO PAPER MODE** - Safe for testing
- High risk - test thoroughly in paper mode first
- No profit guarantees
- Use at your own risk

## Project Structure

```
mvp-kucoin-bot/
├── app/
│   ├── __init__.py
│   ├── main.py          # Main application entry point
│   ├── config.py        # Configuration management
│   ├── data.py          # Data fetching and symbol management
│   ├── strategies.py    # Trading strategies
│   ├── risk.py          # Risk management
│   ├── broker.py        # Paper and live brokers
│   ├── rl.py            # DQN reinforcement learning agent
│   ├── engine.py        # Trading engine
│   └── ui.py            # Web dashboard
├── .env.example         # Environment template
├── .env                 # Your configuration (create from .env.example)
├── requirements.txt     # Python dependencies
└── README.md           # This file
```