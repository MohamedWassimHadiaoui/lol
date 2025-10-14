# AI-Powered KuCoin Futures Trading Bot

A sophisticated, self-learning AI trading bot designed for KuCoin Futures trading. The bot uses advanced machine learning techniques, specifically Deep Q-Learning (DQN), combined with multiple trading strategies to optimize trading decisions and improve profitability over time.

## 🚀 Features

### Core Capabilities
- **Multi-Strategy Trading**: Scalping, Breakout, Momentum Reversal, and Fibonacci Retracement strategies
- **Deep Reinforcement Learning**: DQN-based AI that learns from trading experience
- **Dynamic Strategy Selection**: Automatically chooses the best strategy based on market conditions
- **Advanced Risk Management**: Position sizing, stop-loss, take-profit, and drawdown protection
- **Real-time Execution**: Live trading with KuCoin Futures API integration
- **Comprehensive Monitoring**: Performance tracking and detailed logging

### Technical Analysis
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Bollinger Bands
- EMA/SMA (Exponential/Simple Moving Averages)
- Stochastic Oscillator
- ATR (Average True Range)
- Fibonacci Retracement Levels
- Support/Resistance Detection
- Volume Profile Analysis

### Risk Management
- Dynamic position sizing based on volatility and confidence
- Stop-loss and take-profit automation
- Trailing stops for profit protection
- Maximum drawdown limits
- Daily loss limits
- Emergency stop mechanisms
- Position concentration limits

### Machine Learning
- Deep Q-Network (DQN) implementation
- Double DQN for reduced overestimation bias
- Experience replay for stable learning
- Epsilon-greedy exploration strategy
- Custom trading environment with realistic market simulation
- Continuous learning from trading outcomes

## 📁 Project Structure

```
├── src/
│   ├── api/                    # KuCoin API integration
│   │   └── kucoin_client.py   # Futures API client
│   ├── config/                 # Configuration management
│   │   └── settings.py        # Settings and environment variables
│   ├── execution/              # Trade execution engine
│   │   └── trade_executor.py  # Real-time trading orchestrator
│   ├── ml/                     # Machine learning components
│   │   ├── dqn_agent.py       # Deep Q-Network agent
│   │   ├── rl_trainer.py      # Reinforcement learning trainer
│   │   └── trading_environment.py # Custom trading environment
│   ├── risk/                   # Risk management system
│   │   └── risk_manager.py    # Position sizing and risk controls
│   ├── strategies/             # Trading strategies
│   │   ├── base_strategy.py   # Base strategy class
│   │   ├── scalping_strategy.py
│   │   ├── breakout_strategy.py
│   │   ├── momentum_reversal_strategy.py
│   │   ├── fibonacci_strategy.py
│   │   └── strategy_manager.py # Strategy coordination
│   ├── utils/                  # Utilities and helpers
│   │   ├── technical_indicators.py # Technical analysis
│   │   ├── logger.py          # Logging configuration
│   │   └── monitoring.py      # Performance monitoring
│   └── main.py                 # Main bot orchestrator
├── data/                       # Data storage
├── logs/                       # Log files
├── models/                     # Saved ML models
├── tests/                      # Unit tests
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── run_bot.py                 # Bot runner script
└── README.md                  # This file
```

## 🛠️ Installation

### Prerequisites
- Python 3.8 or higher
- KuCoin Futures account with API access
- Sufficient capital for trading (recommended minimum: $1000)

### Setup Steps

1. **Clone the repository**
```bash
git clone <repository-url>
cd kucoin-futures-ai-trading-bot
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your KuCoin API credentials and trading parameters
```

4. **Set up KuCoin API**
   - Create API key in KuCoin with futures trading permissions
   - Add your API credentials to `.env` file
   - Start with sandbox mode for testing

## ⚙️ Configuration

Edit the `.env` file with your settings:

```env
# KuCoin API Configuration
KUCOIN_API_KEY=your_api_key_here
KUCOIN_SECRET_KEY=your_secret_key_here
KUCOIN_PASSPHRASE=your_passphrase_here
KUCOIN_SANDBOX=true  # Set to false for live trading

# Trading Configuration
TRADING_SYMBOL=BTC/USDT
INITIAL_BALANCE=1000
RISK_PER_TRADE=0.02  # 2% risk per trade
MAX_POSITION_SIZE=0.1  # 10% max position size
STOP_LOSS_PERCENTAGE=0.02
TAKE_PROFIT_PERCENTAGE=0.04

# ML Configuration
TRAINING_EPISODES=1000
BATCH_SIZE=32
LEARNING_RATE=0.001
```

## 🚀 Usage

### Live Trading
```bash
python run_bot.py --mode live
```

### Training Mode
```bash
# Train with fetched market data
python run_bot.py --mode train --episodes 2000

# Train with custom data file
python run_bot.py --mode train --data data/btc_usdt_1h.csv --episodes 1000
```

### Backtesting
```bash
# Backtest strategies only
python run_bot.py --mode backtest --data data/historical_data.csv

# Backtest with trained ML model
python run_bot.py --mode backtest --data data/historical_data.csv --model models/dqn_model_best
```

## 📊 Monitoring and Logging

The bot provides comprehensive monitoring and logging:

### Log Files
- `logs/trading_bot.log` - Main application log
- `logs/trading.log` - Trading-specific events
- `logs/errors.log` - Error messages only
- `logs/performance.log` - Performance metrics

### Performance Metrics
- Real-time P&L tracking
- Win rate and trade statistics
- Sharpe ratio calculation
- Maximum drawdown monitoring
- Strategy performance comparison

### Risk Monitoring
- Position size validation
- Stop-loss enforcement
- Daily loss limits
- Emergency stop triggers

## 🧠 Machine Learning

### Deep Q-Learning (DQN)
The bot uses a sophisticated DQN implementation:

- **State Space**: Market data + technical indicators + position information
- **Action Space**: Buy, Sell, Hold
- **Reward Function**: Based on profit/loss, risk-adjusted returns, and trading costs
- **Network Architecture**: Deep neural network with dropout for regularization
- **Training Features**: Experience replay, target network, epsilon-greedy exploration

### Training Process
1. **Data Collection**: Historical market data with technical indicators
2. **Environment Simulation**: Realistic trading environment with transaction costs
3. **Agent Training**: DQN learns optimal actions through trial and error
4. **Performance Evaluation**: Backtesting on unseen data
5. **Model Deployment**: Integration with live trading system

## 📈 Trading Strategies

### 1. Scalping Strategy
- **Objective**: Capture small price movements with high frequency
- **Indicators**: RSI, Bollinger Bands, MACD, Volume
- **Timeframe**: 1-5 minutes
- **Risk**: Low per trade, high frequency

### 2. Breakout Strategy
- **Objective**: Trade price breakouts from consolidation zones
- **Indicators**: Support/Resistance levels, Volume confirmation
- **Timeframe**: 15 minutes - 1 hour
- **Risk**: Medium, clear stop-loss levels

### 3. Momentum Reversal Strategy
- **Objective**: Trade reversals after price overextensions
- **Indicators**: RSI, Stochastic, Bollinger Bands, Divergence analysis
- **Timeframe**: 30 minutes - 4 hours
- **Risk**: Medium to high, requires precise timing

### 4. Fibonacci Strategy
- **Objective**: Trade reversals at Fibonacci retracement levels
- **Indicators**: Fibonacci levels, trend analysis, volume
- **Timeframe**: 1-4 hours
- **Risk**: Medium, well-defined risk/reward ratios

## ⚠️ Risk Management

### Position Sizing
- Kelly Criterion-inspired sizing
- Volatility-adjusted positions
- Confidence-based scaling
- Maximum position limits

### Stop-Loss Management
- ATR-based stop distances
- Trailing stops for profit protection
- Emergency stop mechanisms
- Position-specific risk limits

### Portfolio Protection
- Maximum daily loss limits
- Drawdown-based position reduction
- Consecutive loss protection
- Emergency position closure

## 🔧 Advanced Configuration

### Strategy Parameters
Each strategy can be fine-tuned through parameters:

```python
# Example: Scalping strategy parameters
scalping_params = {
    'rsi_oversold': 30,
    'rsi_overbought': 70,
    'bb_threshold': 0.8,
    'volume_multiplier': 1.5,
    'profit_target': 0.003,
    'stop_loss': 0.002
}
```

### ML Model Parameters
```python
# DQN configuration
ml_params = {
    'learning_rate': 0.001,
    'batch_size': 32,
    'epsilon_decay': 0.995,
    'memory_size': 10000,
    'target_update_frequency': 100
}
```

## 📋 Performance Optimization

### Best Practices
1. **Start with paper trading** to validate strategies
2. **Use appropriate position sizing** (1-2% risk per trade)
3. **Monitor performance regularly** and adjust parameters
4. **Keep detailed logs** for analysis and improvement
5. **Backtest thoroughly** before live deployment

### Common Issues and Solutions
- **High drawdown**: Reduce position sizes or risk per trade
- **Low win rate**: Adjust strategy parameters or market conditions
- **Execution delays**: Optimize network connection and API calls
- **Memory issues**: Reduce batch size or history length

## 🧪 Testing

### Unit Tests
```bash
python -m pytest tests/
```

### Integration Tests
```bash
python -m pytest tests/integration/
```

### Strategy Backtesting
```bash
python -m pytest tests/strategies/
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

**IMPORTANT**: This trading bot is for educational and research purposes. Cryptocurrency trading involves substantial risk and may result in significant financial losses. 

- **No Guarantee**: Past performance does not guarantee future results
- **Risk Warning**: Only trade with money you can afford to lose
- **Testing Required**: Thoroughly test in sandbox mode before live trading
- **Responsibility**: Users are solely responsible for their trading decisions
- **Compliance**: Ensure compliance with local regulations and exchange terms

## 📞 Support

For questions, issues, or contributions:
- Create an issue on GitHub
- Check the documentation in `/docs`
- Review the logs in `/logs` for troubleshooting

## 🔄 Updates and Roadmap

### Current Version: 1.0.0
- ✅ Multi-strategy implementation
- ✅ DQN reinforcement learning
- ✅ Risk management system
- ✅ Real-time execution
- ✅ Performance monitoring

### Planned Features
- [ ] Additional ML models (PPO, A3C)
- [ ] Multi-asset trading
- [ ] Advanced portfolio optimization
- [ ] Web dashboard interface
- [ ] Mobile notifications
- [ ] Social trading features

---

**Happy Trading! 🚀📈**