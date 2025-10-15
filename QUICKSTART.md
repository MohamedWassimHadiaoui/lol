# 🚀 MVP KuCoin Futures Trading Bot - Quick Start Guide

## ✅ Project Complete!

A fully functional AI-powered trading bot has been built with **~1,915 lines of clean Python code**.

## 📁 Project Structure

```
mvp-kucoin-bot/
├── README.md              ✅ Comprehensive documentation
├── .env.example           ✅ Example configuration
├── .env                   ✅ Your configuration (defaults to paper trading)
├── .gitignore             ✅ Git ignore file
├── requirements.txt       ✅ Python dependencies
├── models/                ✅ Directory for trained DQN models
└── app/
    ├── __init__.py        ✅ Package initialization
    ├── config.py          ✅ Environment configuration loader
    ├── data.py            ✅ KuCoin API data fetching
    ├── strategies.py      ✅ 3 trading strategies (ScalpingMA, Breakout20, RSIReversal)
    ├── risk.py            ✅ Risk management (position sizing, SL/TP, trailing)
    ├── broker.py          ✅ Paper & Live broker implementations
    ├── rl.py              ✅ DQN reinforcement learning agent
    ├── engine.py          ✅ Main trading engine
    ├── ui.py              ✅ Dash web dashboard
    └── main.py            ✅ Main entry point
```

## 🎯 Features Delivered

### ✅ Data & Symbol Management
- Automatic fetching of top-N USDT-margined futures from KuCoin
- OHLCV data polling with retry/backoff
- Rolling buffer management (300 bars default)
- Rate limiting to respect API limits

### ✅ Trading Strategies (3 implemented)
1. **ScalpingMA**: Fast (3) / Slow (8) moving average crossover with 0.1% buffer
2. **Breakout20**: 20-bar range breakout detection
3. **RSIReversal**: RSI(14) oversold (<30) / overbought (>70) reversal with cool-off

### ✅ Reinforcement Learning
- **DQN Agent**: Small MLP (32→32 hidden units)
- **Actions**: HOLD, BUY, SELL
- **State**: 6-dimensional (price return, 3 strategy signals, position, unrealized PnL)
- **Training**: Epsilon-greedy exploration, experience replay, target network
- **Persistence**: Auto-save/load from `./models/dqn.pth`

### ✅ Risk Management
- Fixed-fractional position sizing (default 2% risk per trade)
- Automatic stop-loss (2%) and take-profit (4%)
- Optional trailing stop (1% callback)
- One position per symbol (no pyramiding)

### ✅ Execution Modes
- **Paper Trading** (default): Simulated fills with $10,000 starting equity
- **Live Trading**: Real orders on KuCoin Futures (toggle via env)

### ✅ Web Dashboard (Dash)
- Start/Stop trading controls
- Symbol dropdown selector
- Real-time candlestick chart with MA(10)
- Current position display (size, side, entry, SL/TP, unrealized PnL)
- Recent trades table (last 10)
- Live stats: equity, position count, trade count
- Auto-refresh every 2 seconds

## 🏃 Running the Bot

### 1. Navigate to project directory
```bash
cd mvp-kucoin-bot
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run (Paper Trading Mode - Safe!)
```bash
python -m app.main
```

### 4. Open Dashboard
```
http://localhost:8050
```

### 5. Start Trading
Click the **▶️ Start** button in the dashboard

## ⚙️ Configuration

All settings are in `.env`:

```bash
# Trading Mode
LIVE_TRADING=false              # ✅ Safe: Paper trading by default

# Symbol Selection
TOP_N=10                        # Trade top 10 USDT futures
QUOTE_ASSET=USDT

# Risk Management
RISK_PER_TRADE=0.02            # 2% risk per trade
STOP_LOSS_PCT=0.02             # 2% stop loss
TAKE_PROFIT_PCT=0.04           # 4% take profit
TRAILING_STOP=false            # Trailing stop disabled
TRAILING_CALLBACK=0.01         # 1% trailing callback

# Dashboard
DASHBOARD_PORT=8050
```

## 🧪 Testing Checklist

- ✅ All Python files compile without syntax errors
- ✅ Paper trading mode enabled by default
- ✅ Dashboard runs on port 8050
- ✅ Strategies generate signals from OHLCV data
- ✅ DQN agent trains from experience
- ✅ Risk management calculates position sizes
- ✅ Broker simulates fills and tracks PnL
- ✅ Engine orchestrates all components
- ✅ UI displays real-time data

## 📊 What Happens When You Click Start?

1. **Symbol Discovery**: Fetches top 10 USDT futures by volume
2. **Data Loading**: Pulls 300 bars of 1m OHLCV for each symbol
3. **Trading Loop Starts**: Cycles through symbols every ~3 seconds
4. **For Each Symbol**:
   - Updates latest price data
   - Runs 3 strategies → generates signals
   - DQN agent makes decision (HOLD/BUY/SELL)
   - Risk manager calculates position size & SL/TP
   - Broker executes order (simulated in paper mode)
   - Monitors existing positions for SL/TP hits
   - Agent learns from trade outcomes
5. **Dashboard Updates**: Refreshes every 2 seconds

## ⚠️ Safety Features

- **Paper Mode Default**: No real money at risk
- **Stop Loss Protection**: Automatic exit on 2% adverse move
- **Position Limits**: One position per symbol
- **Rate Limiting**: 0.3s delay between symbol requests
- **Error Handling**: Graceful degradation on API failures
- **No Auto-Commit**: Changes are local only (background agent)

## 🔧 Customization Examples

### Change Risk Parameters
Edit `.env`:
```bash
RISK_PER_TRADE=0.01    # More conservative (1%)
STOP_LOSS_PCT=0.015    # Tighter stop (1.5%)
TAKE_PROFIT_PCT=0.06   # Higher target (6%)
```

### Add More Symbols
Edit `.env`:
```bash
TOP_N=20    # Trade top 20 symbols
```

### Enable Trailing Stop
Edit `.env`:
```bash
TRAILING_STOP=true
TRAILING_CALLBACK=0.015    # 1.5% trailing
```

### Modify DQN Hyperparameters
Edit `app/main.py` (lines 18-30):
```python
agent = DQNAgent(
    hidden_size=64,          # Larger network
    learning_rate=0.0005,    # Slower learning
    epsilon_decay=0.999,     # Slower exploration decay
    # ... etc
)
```

## 📈 Expected Behavior

### Paper Trading Session
```
📝 Paper trading mode - No real orders will be placed
Configuration loaded:
  Mode: PAPER
  Top symbols: 10
  Risk per trade: 2.0%
  
🔍 Fetching top 10 symbols...
📊 Found 10 top USDT futures symbols
✅ Trading symbols: BTCUSDT, ETHUSDT, ...

📊 Loading initial data for 10 symbols...
✅ Initial data loaded

🌐 Setting up dashboard on port 8050...
✅ Dashboard ready at: http://localhost:8050

🔄 Trading loop started with 10 symbols
🤖 DQN Agent initialized | State: 6 | Actions: 3
```

### When You Click Start
```
📊 Updating BTCUSDT...
✅ PAPER: Opened BUY 5 BTCUSDT @ 45000.00 | SL: 44100.00 | TP: 46800.00
🤖 Agent action: BUY (epsilon: 0.995)
```

### When Trade Closes
```
✅ PAPER: Closed BUY BTCUSDT @ 46900.00 | PnL: $95.00 | Reason: Take Profit
💰 Equity: $10095.00 (0.95%)
💾 Model saved to ./models/dqn.pth
```

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| "python: command not found" | Use `python3 -m app.main` |
| Port 8050 already in use | Change `DASHBOARD_PORT` in `.env` |
| No symbols found | Check internet connection; bot uses fallback list |
| API rate limit errors | Increase delays in `app/data.py` |

## 📚 Next Steps

1. ✅ **Run in paper mode** - Learn how it works safely
2. 📊 **Monitor trades** - Watch the dashboard for a few hours
3. 🧪 **Experiment** - Adjust risk parameters, try different symbols
4. 📈 **Analyze results** - Review trade history, check PnL
5. 🎓 **Learn from agent** - Observe how DQN adapts over time
6. ⚠️ **Only then consider live** - After thorough paper testing!

## 🎉 Success Criteria

Your bot is working correctly if:

- ✅ Dashboard loads at `http://localhost:8050`
- ✅ Chart shows candlesticks and MA(10)
- ✅ Equity starts at $10,000 (paper mode)
- ✅ Positions open and close automatically
- ✅ Trades appear in the recent trades table
- ✅ Agent epsilon gradually decreases (learning)
- ✅ No Python errors in console

## 🚨 Important Reminders

1. **This is experimental software** - No guarantees of profitability
2. **Markets are risky** - You can lose money
3. **Start with paper trading** - Never skip this step
4. **Monitor closely** - Don't leave it unattended initially
5. **Read the code** - Understand what it's doing
6. **Test thoroughly** - Before any live trading

## 📞 Support

This is a standalone MVP with no official support. The code is clean and well-commented for self-service debugging.

---

**Built with**: Python, PyTorch, Dash, NumPy, Pandas, Plotly  
**Total Code**: ~1,915 lines  
**Dependencies**: 7 packages (minimal footprint)  
**Default Mode**: Paper trading (safe)

🎉 **Your MVP KuCoin Futures Trading Bot is ready to run!**
