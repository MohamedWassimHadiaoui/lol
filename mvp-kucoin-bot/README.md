# KuCoin Futures Trading Bot MVP

A minimal viable AI-powered trading bot for KuCoin Futures with reinforcement learning, multiple strategies, and comprehensive risk management.

## ⚠️ IMPORTANT DISCLAIMER

**This is experimental software for educational purposes. Trading cryptocurrencies involves substantial risk of loss. Use at your own risk. No profit guarantees. Always test in paper trading mode first.**

## Features

### 🎯 Core Functionality
- **Multi-Strategy Trading**: Scalping MA, Breakout20, RSI Reversal
- **AI Agent**: Tiny DQN with epsilon-greedy exploration
- **Risk Management**: Fixed-fractional sizing, stop-loss, take-profit, optional trailing stops
- **Dual Mode**: Paper trading (default) and live trading
- **Real-time Dashboard**: Web interface with charts, positions, and trade history

### 📊 Strategies
1. **Scalping MA**: 3/8 period moving average crossover with buffer
2. **Breakout20**: 20-bar range breakout detection
3. **RSI Reversal**: RSI(14) oversold/overbought signals with cooldown

### 🤖 AI Agent
- **Architecture**: Small MLP (32→32) with ReLU activation
- **Actions**: HOLD, BUY, SELL
- **State Vector**: Last return, strategy signals, position flag
- **Training**: Experience replay, target network, epsilon decay

### 🛡️ Risk Management
- **Position Sizing**: Fixed-fractional (1-2% risk per trade)
- **Stop Loss**: Configurable percentage (default 2%)
- **Take Profit**: Configurable percentage (default 4%)
- **Trailing Stop**: Optional with callback percentage
- **Trade Validation**: Maximum position size limits

## Quick Start

### 1. Setup
```bash
# Clone or extract the project
cd mvp-kucoin-bot

# Copy environment template
cp .env.example .env

# Edit .env with your settings (API keys only needed for live trading)
nano .env
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run (Paper Trading)
```bash
python -m app.main
```

### 4. Access Dashboard
Open your browser to: `http://localhost:8050`

## Configuration

### Environment Variables (.env)

#### API Configuration
```bash
KUCOIN_API_KEY=your_api_key_here          # Required for live trading
KUCOIN_API_SECRET=your_api_secret_here    # Required for live trading
KUCOIN_API_PASSPHRASE=your_passphrase     # Required for live trading
KUCOIN_SANDBOX=true                       # Use sandbox for testing
```

#### Trading Settings
```bash
LIVE_TRADING=false                        # false=paper, true=live
TOP_N=10                                  # Number of top symbols to trade
QUOTE_ASSET=USDT                          # Quote currency
TIMEFRAME=1m                              # Timeframe (1m, 5m, 15m, etc.)
MAX_BARS=300                              # Historical bars to maintain
```

#### Risk Management
```bash
RISK_PER_TRADE=0.02                       # 2% risk per trade
STOP_LOSS_PCT=0.02                        # 2% stop loss
TAKE_PROFIT_PCT=0.04                      # 4% take profit
TRAILING_STOP=false                       # Enable trailing stops
TRAILING_CALLBACK=0.01                    # 1% trailing callback
```

#### Dashboard
```bash
DASHBOARD_PORT=8050                       # Web dashboard port
```

## Dashboard Features

### 🎮 Control Panel
- **Start/Stop Trading**: Toggle bot execution
- **Symbol Selection**: Choose symbol to view
- **Status Indicator**: Real-time trading status

### 📈 Price Chart
- **Candlestick Chart**: OHLCV data visualization
- **Moving Average**: MA(10) overlay
- **Position Markers**: Entry points and stop/take levels
- **Real-time Updates**: 2-second refresh interval

### 📊 Information Panels
- **Account Info**: Equity, trade count, win rate, total PnL
- **Open Position**: Current position details and unrealized PnL
- **Recent Trades**: Last 10 completed trades with PnL
- **AI Agent Stats**: Epsilon, training steps, memory usage

## Live Trading Setup

### 1. Get KuCoin API Keys
1. Register at [KuCoin](https://www.kucoin.com)
2. Go to API Management
3. Create new API key with futures trading permissions
4. Note down: API Key, Secret, Passphrase

### 2. Configure for Live Trading
```bash
# Edit .env file
KUCOIN_API_KEY=your_actual_api_key
KUCOIN_API_SECRET=your_actual_secret
KUCOIN_API_PASSPHRASE=your_actual_passphrase
KUCOIN_SANDBOX=false                      # Use live environment
LIVE_TRADING=true                         # Enable live trading
```

### 3. Start with Small Risk
```bash
RISK_PER_TRADE=0.01                       # Start with 1% risk
```

## Project Structure

```
mvp-kucoin-bot/
├── README.md                             # This file
├── .env.example                          # Environment template
├── .env                                  # Your configuration
├── requirements.txt                      # Python dependencies
├── models/                               # AI model storage
├── storage/                              # Data storage
└── app/
    ├── __init__.py                       # Package init
    ├── main.py                           # Main entry point
    ├── config.py                         # Configuration management
    ├── data.py                           # Data fetching and management
    ├── strategies.py                     # Trading strategies
    ├── risk.py                           # Risk management
    ├── broker.py                         # Paper and live brokers
    ├── rl.py                             # Reinforcement learning agent
    ├── engine.py                         # Trading coordination
    └── ui.py                             # Web dashboard
```

## Architecture Overview

### Data Flow
1. **Data Manager**: Fetches OHLCV from KuCoin API
2. **Strategies**: Generate trading signals from market data
3. **RL Agent**: Makes final trading decisions using strategy signals
4. **Risk Manager**: Calculates position sizes and stop/take levels
5. **Broker**: Executes trades (paper or live)
6. **Engine**: Coordinates the entire pipeline
7. **Dashboard**: Provides real-time monitoring and control

### Key Components

#### Data Management
- REST API polling with rate limiting
- Rolling buffer for historical data
- Automatic symbol discovery and ranking

#### Strategy System
- Modular strategy architecture
- Individual signal generation
- Consensus mechanism for strategy fusion

#### RL Agent
- PyTorch-based DQN implementation
- Experience replay buffer
- Epsilon-greedy exploration
- Model persistence

#### Risk System
- Fixed-fractional position sizing
- Dynamic stop-loss and take-profit
- Optional trailing stops
- Trade validation

#### Execution
- Paper trading simulation
- Live KuCoin Futures API integration
- Order management and position tracking

## Safety Features

### Paper Trading Default
- All trading starts in paper mode
- No real money at risk during testing
- Full simulation of trading mechanics

### Risk Controls
- Maximum position size limits
- Stop-loss enforcement
- Take-profit automation
- Account equity protection

### Error Handling
- Graceful API error recovery
- Data validation and sanitization
- Automatic retry mechanisms
- Comprehensive logging

## Troubleshooting

### Common Issues

#### "No trading symbols found"
- Check internet connection
- Verify KuCoin API is accessible
- Try increasing TOP_N value

#### "Data update failed"
- Check API rate limits
- Verify symbol availability
- Restart the application

#### "Failed to place order" (Live Trading)
- Verify API credentials
- Check account balance
- Ensure futures trading is enabled

#### Dashboard not loading
- Check if port 8050 is available
- Try different port in DASHBOARD_PORT
- Verify all dependencies installed

### Debug Mode
Add debug logging by modifying the main.py file to include:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Performance Notes

### Resource Usage
- **Memory**: ~100-200MB typical usage
- **CPU**: Low usage, spikes during training
- **Network**: Moderate API calls (respects rate limits)
- **Storage**: Minimal (model files ~1MB)

### Optimization Tips
- Reduce MAX_BARS for lower memory usage
- Increase update intervals for lower API usage
- Use fewer symbols (TOP_N) for faster processing
- Disable trailing stops if not needed

## Development

### Adding New Strategies
1. Inherit from `BaseStrategy` in `strategies.py`
2. Implement `generate_signal()` method
3. Add to `StrategyManager`

### Modifying RL Agent
1. Edit network architecture in `rl.py`
2. Adjust state vector in `get_state()`
3. Modify reward function in `calculate_reward()`

### Extending Dashboard
1. Add new callbacks in `ui.py`
2. Create new layout components
3. Update CSS styling

## License

This project is provided as-is for educational purposes. Use at your own risk.

## Support

This is an MVP (Minimum Viable Product) designed for learning and experimentation. For production use, consider additional features like:

- Multiple timeframe analysis
- Advanced order types
- Portfolio management
- Backtesting framework
- Advanced risk metrics
- Database integration
- API rate limit optimization
- WebSocket data feeds

---

**Remember: Always test thoroughly in paper trading mode before risking real capital!**