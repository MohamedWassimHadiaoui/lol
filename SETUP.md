# Setup Guide - KuCoin Futures AI Trading Bot

This guide will walk you through setting up and running the KuCoin Futures AI Trading Bot.

## Prerequisites

1. **Python 3.8 or higher**
   ```bash
   python --version
   ```

2. **KuCoin Account**
   - Sign up at [KuCoin](https://www.kucoin.com)
   - Complete KYC verification
   - Enable Futures trading

3. **KuCoin Futures API Credentials**
   - Go to API Management in your KuCoin account
   - Create new API key
   - Grant trading permissions (NOT withdrawal)
   - Save your API Key, Secret, and Passphrase securely

## Step-by-Step Setup

### 1. Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

If you encounter issues, install packages individually:
```bash
pip install numpy pandas python-dotenv pyyaml
pip install kucoin-futures-python requests
pip install ta pandas-ta
pip install tensorflow keras scikit-learn
pip install colorlog python-dateutil
```

### 2. Configure API Credentials

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
KUCOIN_API_KEY=your_actual_api_key
KUCOIN_API_SECRET=your_actual_api_secret
KUCOIN_API_PASSPHRASE=your_actual_passphrase
ENVIRONMENT=sandbox
```

**⚠️ IMPORTANT**: 
- Never share or commit your API credentials
- Keep your `.env` file secure
- Use IP whitelist if possible

### 3. Configure Trading Parameters

Edit `config/config.yaml` to customize the bot:

#### Basic Configuration
```yaml
api:
  sandbox: true  # Start with true for testing!

trading:
  symbol: "XBTUSDTM"  # BTC/USDT perpetual
  timeframe: "1m"
  max_positions: 3
```

#### Risk Management
```yaml
risk:
  risk_per_trade: 0.02  # 2% per trade
  max_leverage: 5
  stop_loss_pct: 0.01   # 1% stop loss
  take_profit_pct: 0.02 # 2% take profit
  max_daily_loss: 0.05  # 5% max daily loss
```

### 4. Test in Sandbox Mode

**ALWAYS test in sandbox first!**

```bash
# Make sure sandbox is enabled in config.yaml
api:
  sandbox: true
```

Run the bot:
```bash
python run.py
```

Or directly:
```bash
python -m src.bot
```

### 5. Monitor the Bot

Watch the console output:
- Current price and balance
- Strategy signals
- Trade executions
- Performance metrics
- RL training progress

Check the log file:
```bash
tail -f logs/trading_bot.log
```

### 6. Understand the Bot's Behavior

#### First Hour (Exploration Phase)
- Bot explores different strategies
- High epsilon (exploration rate)
- Learning market patterns
- Building experience buffer

#### After 100+ Trades
- More exploitation, less exploration
- Improved decision making
- Better strategy selection
- Model saved to `models/dqn_model.h5`

### 7. Switch to Live Trading (When Ready)

**Only after successful sandbox testing!**

1. Update configuration:
```yaml
api:
  sandbox: false  # Enable live trading
```

2. Start with small positions:
```yaml
risk:
  risk_per_trade: 0.01  # Reduce to 1%
  max_leverage: 2       # Reduce leverage
```

3. Monitor closely for first few days

4. Gradually increase position sizes as confidence grows

## Configuration Tips

### Conservative Settings (Recommended for Beginners)
```yaml
risk:
  risk_per_trade: 0.01
  max_leverage: 2
  stop_loss_pct: 0.015
  take_profit_pct: 0.03
  max_daily_loss: 0.03
```

### Moderate Settings
```yaml
risk:
  risk_per_trade: 0.02
  max_leverage: 3
  stop_loss_pct: 0.01
  take_profit_pct: 0.02
  max_daily_loss: 0.05
```

### Aggressive Settings (Advanced Users Only)
```yaml
risk:
  risk_per_trade: 0.03
  max_leverage: 5
  stop_loss_pct: 0.008
  take_profit_pct: 0.025
  max_daily_loss: 0.07
```

## Strategy Selection

### Enable/Disable Strategies

In `config/config.yaml`:
```yaml
strategies:
  enabled:
    - scalping           # Quick profits, many trades
    - breakout          # Momentum trades
    - momentum_reversal # Reversal trades
    - fibonacci_retracement # Level-based trades
```

### Strategy Characteristics

| Strategy | Trade Frequency | Hold Time | Risk/Reward | Best Markets |
|----------|----------------|-----------|-------------|--------------|
| Scalping | Very High | 1-10 min | 1:1.5 | Volatile |
| Breakout | Medium | 15-60 min | 1:2 | Trending |
| Momentum Reversal | Medium | 10-30 min | 1:2.5 | Range-bound |
| Fibonacci | Low | 30-120 min | 1:2 | Trending |

## Reinforcement Learning Settings

### Learning Rate
```yaml
rl:
  learning_rate: 0.001  # Default
  # 0.0001 - Slower, more stable learning
  # 0.01   - Faster, potentially unstable
```

### Exploration vs Exploitation
```yaml
rl:
  epsilon_start: 1.0   # Start with full exploration
  epsilon_end: 0.01    # End with 1% exploration
  epsilon_decay: 0.995 # How fast to reduce exploration
```

### Memory and Training
```yaml
rl:
  memory_size: 10000      # Experiences to remember
  batch_size: 32          # Training batch size
  training_freq: 4        # Train every N steps
  target_update_freq: 10  # Update target network
```

## Monitoring and Maintenance

### Daily Tasks
1. Check bot is running
2. Review performance metrics
3. Check for errors in logs
4. Verify positions are within limits

### Weekly Tasks
1. Review weekly performance
2. Adjust parameters if needed
3. Check model is saving properly
4. Backup important files

### Monthly Tasks
1. Analyze overall strategy performance
2. Consider strategy adjustments
3. Review risk parameters
4. Update dependencies

## Troubleshooting

### Bot Won't Start
```bash
# Check Python version
python --version  # Should be 3.8+

# Verify dependencies
pip list | grep tensorflow
pip list | grep pandas

# Check config file syntax
python -c "import yaml; yaml.safe_load(open('config/config.yaml'))"
```

### API Connection Errors
```bash
# Test API credentials
python -c "from src.api.kucoin_client import KuCoinFuturesClient; 
client = KuCoinFuturesClient('key', 'secret', 'pass', True); 
print(client.get_account_overview())"
```

### No Trades Executing
- Check if strategies are enabled
- Verify account has sufficient balance
- Review signal confidence thresholds
- Check if daily loss limit reached

### High Loss Rate
- Reduce position sizes
- Tighten stop losses
- Reduce leverage
- Disable aggressive strategies
- Review market conditions

## Performance Optimization

### Improve Win Rate
1. Increase confidence thresholds
2. Enable only best-performing strategies
3. Improve risk/reward ratios
4. Use tighter stop losses

### Improve Profitability
1. Let winners run (wider take profits)
2. Cut losers quickly (tight stop losses)
3. Increase position sizes gradually
4. Focus on high-confidence trades

### Improve Learning
1. Increase memory size
2. Adjust learning rate
3. Train more frequently
4. Collect more diverse experiences

## Safety Checklist

Before going live:

- [ ] Tested thoroughly in sandbox mode
- [ ] Understand all configuration parameters
- [ ] Set appropriate risk limits
- [ ] Have stop-loss on every trade
- [ ] Limited daily loss amount
- [ ] Using reasonable leverage
- [ ] Monitoring logs regularly
- [ ] API permissions are correct (no withdrawal)
- [ ] Starting with small position sizes
- [ ] Have emergency stop plan

## Getting Help

If you encounter issues:

1. Check the logs: `logs/trading_bot.log`
2. Review this setup guide
3. Read the main README.md
4. Check configuration syntax
5. Verify API credentials

## Next Steps

Once setup is complete:

1. ✅ Run in sandbox for at least 1 week
2. ✅ Achieve positive PnL in sandbox
3. ✅ Understand bot behavior
4. ✅ Review all trades
5. ✅ Adjust parameters as needed
6. ✅ Start live trading with caution

---

**Remember**: The goal is consistent profitability, not quick gains. Take your time to understand the bot and configure it properly.

**Good luck and trade safely! 🚀**
