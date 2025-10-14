# KuCoin Futures AI Trading Bot

A sophisticated AI-powered trading bot for KuCoin Futures that uses Reinforcement Learning (Deep Q-Learning) to optimize trading decisions and continuously improve performance over time.

## 🚀 Features

### Core Capabilities
- **Multiple Trading Strategies**: Scalping, Breakout, Momentum Reversal, and Fibonacci Retracement
- **Deep Reinforcement Learning**: DQN (Deep Q-Network) agent that learns from past trades
- **Advanced Risk Management**: Dynamic position sizing, stop-loss, take-profit, and trailing stops
- **Real-time Technical Analysis**: RSI, MACD, Bollinger Bands, Moving Averages, and more
- **Live Trading**: Direct integration with KuCoin Futures API
- **Performance Tracking**: Comprehensive logging and performance metrics

### Trading Strategies

1. **Scalping Strategy**
   - Quick trades to capture small price movements
   - Targets 0.3% profit with tight stop-losses
   - Uses RSI and Bollinger Bands for entry signals

2. **Breakout Strategy**
   - Trades when price breaks through support/resistance
   - Requires high volume confirmation
   - 2:1 risk-reward ratio

3. **Momentum Reversal Strategy**
   - Identifies overextended price movements
   - Uses RSI divergence and MACD crossovers
   - Catches reversals at extreme levels

4. **Fibonacci Retracement Strategy**
   - Trades at key Fibonacci levels (0.236, 0.382, 0.5, 0.618, 0.786)
   - Confirms with trend direction and momentum
   - High-probability support/resistance zones

### Reinforcement Learning

The bot uses **Deep Q-Learning (DQN)** to:
- Learn optimal entry and exit points
- Adapt to changing market conditions
- Improve decision-making over time
- Balance exploration vs exploitation

The RL agent can:
- Agree with strategies (boosting confidence)
- Disagree with strategies (reducing confidence)
- Initiate trades independently
- Override poor decisions

### Risk Management

- **Position Sizing**: Dynamic calculation based on account balance and stop-loss distance
- **Leverage Control**: Intelligent leverage selection (max 5x)
- **Stop-Loss Protection**: Automatic stop-loss on every trade
- **Trailing Stops**: Lock in profits as trades move favorably
- **Daily Loss Limits**: Maximum 5% daily loss protection
- **Risk per Trade**: 1-2% of account balance per trade

## 📋 Requirements

- Python 3.8+
- KuCoin Futures Account
- API credentials (Key, Secret, Passphrase)

## 🛠️ Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd workspace
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure API credentials**

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` and add your KuCoin API credentials:
```
KUCOIN_API_KEY=your_api_key_here
KUCOIN_API_SECRET=your_api_secret_here
KUCOIN_API_PASSPHRASE=your_api_passphrase_here
```

4. **Configure trading parameters** (optional)

Edit `config/config.yaml` to customize:
- Trading symbol and timeframe
- Risk parameters
- Strategy settings
- RL hyperparameters

## 🚦 Usage

### Start the Bot

```bash
python -m src.bot
```

Or use the convenience script:
```bash
python run.py
```

### First Time Setup

1. **Test in Sandbox Mode** (recommended)
   - The bot starts in sandbox mode by default
   - Test with virtual funds first
   - Monitor behavior and performance

2. **Enable Live Trading**
   - Once satisfied with sandbox performance
   - Set `api.sandbox: false` in `config/config.yaml`
   - Start with small position sizes

### Monitoring

The bot logs all activity to:
- Console (colored output)
- Log file: `logs/trading_bot.log`

Key metrics tracked:
- Current price and account balance
- Open positions
- Win rate and total PnL
- RL training progress

## 📊 Configuration

### Main Settings (`config/config.yaml`)

```yaml
# Trading Configuration
trading:
  symbol: "XBTUSDTM"  # BTC/USDT perpetual futures
  timeframe: "1m"
  max_positions: 3

# Risk Management
risk:
  risk_per_trade: 0.02  # 2%
  max_leverage: 5
  stop_loss_pct: 0.01  # 1%
  take_profit_pct: 0.02  # 2%
  max_daily_loss: 0.05  # 5%

# Reinforcement Learning
rl:
  enabled: true
  learning_rate: 0.001
  gamma: 0.95
  epsilon_start: 1.0
  epsilon_decay: 0.995
```

## 🏗️ Architecture

```
src/
├── api/                    # KuCoin API integration
│   └── kucoin_client.py
├── analysis/               # Technical analysis
│   └── technical_indicators.py
├── strategies/             # Trading strategies
│   ├── base_strategy.py
│   ├── scalping.py
│   ├── breakout.py
│   ├── momentum_reversal.py
│   └── fibonacci_retracement.py
├── rl/                     # Reinforcement learning
│   ├── dqn_agent.py
│   └── replay_buffer.py
├── risk/                   # Risk management
│   └── risk_manager.py
├── execution/              # Trade execution
│   └── execution_engine.py
├── utils/                  # Utilities
│   ├── logger.py
│   └── config_loader.py
└── bot.py                  # Main orchestrator
```

## 🔒 Security Best Practices

1. **API Permissions**: Only grant necessary permissions (trading, not withdrawal)
2. **Environment Variables**: Never commit `.env` file to version control
3. **Sandbox Testing**: Always test in sandbox before live trading
4. **IP Whitelist**: Restrict API key to specific IP addresses
5. **Start Small**: Begin with minimal position sizes

## 📈 Performance Optimization

### The bot improves over time through:

1. **Experience Replay**: Learns from past trades stored in memory
2. **Target Network Updates**: Stabilizes learning process
3. **Epsilon Decay**: Gradually shifts from exploration to exploitation
4. **Strategy Combination**: Leverages both traditional and AI strategies

### Model Persistence

- Models saved every 100 trades to `models/dqn_model.h5`
- Automatically loads previous model on restart
- Continues learning from where it left off

## ⚠️ Disclaimers

- **Trading Risk**: Trading cryptocurrencies involves substantial risk of loss
- **No Guarantees**: Past performance does not guarantee future results
- **Use at Your Own Risk**: This bot is for educational purposes
- **Test Thoroughly**: Always test in sandbox mode first
- **Monitor Regularly**: Keep an eye on bot performance
- **Capital Risk**: Only trade with money you can afford to lose

## 🛠️ Troubleshooting

### Common Issues

1. **API Connection Errors**
   - Verify API credentials are correct
   - Check if API key has trading permissions
   - Ensure IP is whitelisted (if applicable)

2. **Insufficient Market Data**
   - Check internet connection
   - Verify symbol is correct
   - Ensure KuCoin API is accessible

3. **Model Loading Failures**
   - Delete `models/dqn_model.h5` to start fresh
   - Check TensorFlow installation

4. **Trading Disabled**
   - Check if daily loss limit reached
   - Verify account has sufficient balance
   - Review risk management settings

## 🔧 Advanced Configuration

### Adding Custom Strategies

1. Create new strategy class in `src/strategies/`
2. Inherit from `BaseStrategy`
3. Implement `analyze()` and `get_position_size()` methods
4. Add to enabled strategies in config

### Adjusting RL Parameters

- **Learning Rate**: Controls how fast the agent learns
- **Gamma**: Importance of future rewards (0-1)
- **Epsilon**: Exploration vs exploitation balance
- **Batch Size**: Number of experiences per training step

## 📚 Further Reading

- [KuCoin Futures API Documentation](https://docs.kucoin.com/futures/)
- [Deep Q-Learning Research Paper](https://www.nature.com/articles/nature14236)
- [Technical Analysis Basics](https://www.investopedia.com/technical-analysis-4689657)

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is provided as-is for educational purposes.

## 🙏 Acknowledgments

- KuCoin for providing the Futures API
- The TensorFlow team for deep learning framework
- The trading community for strategy insights

---

**Happy Trading! May your profits be high and your losses be low! 📈💰**

*Remember: The best trader is a disciplined trader. Set your risk limits and stick to them.*
