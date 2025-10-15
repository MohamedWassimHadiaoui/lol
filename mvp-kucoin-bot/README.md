# 🤖 MVP KuCoin Futures Trading Bot

A minimal viable AI-powered trading bot for KuCoin Futures with reinforcement learning, multiple strategies, and a live dashboard.

## ⚠️ DISCLAIMER

**This is experimental software. Trading cryptocurrencies and futures carries significant financial risk. You can lose money. This bot is provided for educational purposes only. Always test in paper trading mode first. Use at your own risk.**

## 🎯 Features

- **Multi-Strategy Trading**: ScalpingMA, Breakout20, RSI Reversal
- **Reinforcement Learning**: DQN agent with epsilon-greedy exploration
- **Risk Management**: Fixed-fractional position sizing, stop-loss, take-profit, optional trailing stops
- **Paper & Live Trading**: Toggle between simulation and real trading
- **Web Dashboard**: Monitor positions, trades, and charts in real-time
- **Top Symbol Scanning**: Automatically trade the most active USDT-margined futures

## 📋 Requirements

- Python 3.8+
- KuCoin Futures account (for live trading)
- Internet connection

## 🚀 Quick Start

### 1. Installation

```bash
# Clone or download the project
cd mvp-kucoin-bot

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your settings
# For paper trading, just use defaults
# For live trading, add your KuCoin API credentials
```

**Environment Variables:**

- `KUCOIN_API_KEY`: Your KuCoin API key (required for live)
- `KUCOIN_API_SECRET`: Your KuCoin API secret (required for live)
- `KUCOIN_API_PASSPHRASE`: Your KuCoin API passphrase (required for live)
- `LIVE_TRADING`: Set to `true` for live trading, `false` for paper (default: `false`)
- `TOP_N`: Number of top symbols to trade (default: `10`)
- `RISK_PER_TRADE`: Risk per trade as decimal (default: `0.02` = 2%)
- `STOP_LOSS_PCT`: Stop loss percentage (default: `0.02` = 2%)
- `TAKE_PROFIT_PCT`: Take profit percentage (default: `0.04` = 4%)

### 3. Run the Bot

```bash
python -m app.main
```

The dashboard will be available at: **http://localhost:8050**

### 4. Using the Dashboard

1. Open the dashboard in your web browser
2. Click **▶️ Start** to begin trading
3. Select a symbol from the dropdown to view its chart
4. Monitor:
   - Current equity
   - Open positions
   - Recent trades
   - Live price chart
5. Click **⏸️ Stop** to pause trading

## 📁 Project Structure

```
mvp-kucoin-bot/
├── README.md              # This file
├── .env.example           # Example environment configuration
├── .env                   # Your environment configuration
├── requirements.txt       # Python dependencies
└── app/
    ├── __init__.py        # Package initialization
    ├── main.py            # Main entry point
    ├── config.py          # Configuration loader
    ├── data.py            # Data fetching (symbols, OHLCV)
    ├── strategies.py      # Trading strategies
    ├── risk.py            # Risk management
    ├── broker.py          # Paper & Live brokers
    ├── rl.py              # DQN reinforcement learning agent
    ├── engine.py          # Trading engine
    └── ui.py              # Dash dashboard
```

## 🧠 How It Works

### Data Flow

1. **Symbol Selection**: Fetches top N USDT-margined futures by volume
2. **Data Collection**: Polls 1-minute OHLCV candles for each symbol
3. **Strategy Signals**: Runs 3 strategies on each symbol:
   - **ScalpingMA**: Fast (3) / Slow (8) moving average crossover
   - **Breakout20**: 20-bar range breakout
   - **RSIReversal**: RSI(14) oversold/overbought reversal
4. **RL Decision**: DQN agent processes:
   - Last price return
   - Strategy signals (3 binary flags)
   - Current position state
   - Action: HOLD, BUY, or SELL
5. **Risk Management**: Calculates position size, stop-loss, take-profit
6. **Execution**: Places orders via Paper or Live broker
7. **Monitoring**: Updates dashboard every 2 seconds

### Reinforcement Learning

- **State**: 6-dimensional vector (price return, 3 strategy signals, position flag, unrealized PnL%)
- **Actions**: HOLD (0), BUY (1), SELL (2)
- **Reward**: Sign of PnL (+1 for profit, -1 for loss)
- **Network**: Small MLP (32→32 hidden units)
- **Training**: Experience replay with target network
- **Exploration**: Epsilon-greedy (starts at 1.0, decays to 0.1)

The agent learns from trading outcomes and adapts its strategy over time.

## ⚙️ Configuration Details

### Risk Parameters

- **RISK_PER_TRADE**: Fraction of equity to risk per trade (e.g., 0.02 = 2%)
- **STOP_LOSS_PCT**: Distance from entry to stop loss (e.g., 0.02 = 2%)
- **TAKE_PROFIT_PCT**: Distance from entry to take profit (e.g., 0.04 = 4%)
- **TRAILING_STOP**: Enable/disable trailing stop (default: `false`)
- **TRAILING_CALLBACK**: Trailing stop callback percentage (default: 0.01 = 1%)

### Data Settings

- **TIMEFRAME**: Candlestick timeframe (default: `1m`)
- **MAX_BARS**: Number of historical bars to maintain (default: `300`)
- **TOP_N**: Number of symbols to trade (default: `10`)

### Trading Mode

- **Paper Trading** (default): Simulates trades with fake money
  - Starting equity: $10,000
  - No real API calls for orders
  - Safe for testing and learning

- **Live Trading**: Places real orders on KuCoin
  - Requires valid API credentials
  - Uses real money - **BE CAREFUL!**
  - Test thoroughly in paper mode first

## 🔧 Advanced Usage

### Modifying Strategies

Edit `app/strategies.py` to customize or add strategies:

```python
class MyStrategy:
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        # Your logic here
        return "BUY" or "SELL" or None
```

Add it to `get_all_strategies()` to include in the bot.

### Adjusting RL Parameters

Edit `app/main.py` to modify DQN hyperparameters:

```python
agent = DQNAgent(
    state_size=6,
    action_size=3,
    hidden_size=32,        # Network size
    learning_rate=0.001,    # Learning rate
    gamma=0.95,             # Discount factor
    epsilon_start=1.0,      # Initial exploration
    epsilon_min=0.1,        # Minimum exploration
    epsilon_decay=0.995,    # Exploration decay
    batch_size=32,          # Training batch size
    buffer_size=5000,       # Replay buffer size
    target_update_freq=200  # Target network update frequency
)
```

### Saving/Loading the Agent

The agent automatically saves to `./models/dqn.pth` when stopped and loads on startup if the file exists.

## 🐛 Troubleshooting

### "No symbols found"
- Check your internet connection
- KuCoin API might be temporarily unavailable
- The bot falls back to common symbols (BTC, ETH, etc.)

### "API error" messages
- Verify your API credentials in `.env`
- Check API key permissions (needs Futures trading enabled)
- Ensure your IP is whitelisted on KuCoin (if IP restrictions enabled)

### Dashboard not loading
- Check if port 8050 is already in use
- Try changing `DASHBOARD_PORT` in `.env`
- Ensure firewall allows local connections

### "Only X bars loaded"
- KuCoin may have rate limits
- The bot will retry with backoff
- Some new symbols may have limited history

## 📊 Performance Notes

- **CPU**: Lightweight, runs on minimal resources
- **Memory**: ~200-500MB depending on number of symbols
- **Network**: Moderate bandwidth for API polling
- **Latency**: 1-3 second decision cycle per symbol

## 🛡️ Safety Features

- **Paper mode by default**: No real trading unless explicitly enabled
- **Rate limiting**: Built-in delays to respect API limits
- **Stop-loss protection**: Automatic position exit on adverse moves
- **Position limits**: One position per symbol
- **Error handling**: Graceful degradation on API errors

## 📚 Further Development

Potential enhancements (not included in MVP):

- WebSocket streaming for faster data
- Multiple timeframe analysis
- More sophisticated RL (PPO, A3C)
- Backtesting framework
- Performance analytics
- Email/SMS alerts
- Multi-exchange support

## 📄 License

This project is provided as-is for educational purposes. No warranty or guarantee of any kind.

## 🤝 Contributing

This is an MVP/prototype. Feel free to fork and improve!

## 📞 Support

This is a standalone MVP with no official support. Use at your own risk.

---

**Remember**: Never trade with money you can't afford to lose. Always start with paper trading. Cryptocurrency markets are highly volatile and risky.
