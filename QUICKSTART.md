# Quick Start Guide

Get the KuCoin Futures AI Trading Bot running in 5 minutes!

## 🚀 Quick Installation

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup API credentials
cp .env.example .env
# Edit .env with your KuCoin API credentials

# 3. Run the bot (in sandbox mode)
python run.py
```

That's it! The bot will start trading in sandbox mode.

## 📝 Minimal Configuration

For your first run, you only need to configure:

### 1. API Credentials (`.env`)
```env
KUCOIN_API_KEY=your_key_here
KUCOIN_API_SECRET=your_secret_here
KUCOIN_API_PASSPHRASE=your_passphrase_here
```

### 2. (Optional) Basic Settings (`config/config.yaml`)
```yaml
api:
  sandbox: true  # ALWAYS start with true!

trading:
  symbol: "XBTUSDTM"  # BTC/USDT futures
  
risk:
  risk_per_trade: 0.02  # 2% per trade
  max_leverage: 3
```

## 🎯 What Happens Next?

1. **Bot starts** in sandbox mode with virtual money
2. **Fetches market data** every 60 seconds
3. **Analyzes** with 4 different strategies
4. **Places trades** when high-confidence signals appear
5. **Learns** from each trade using AI
6. **Improves** decision-making over time

## 📊 What You'll See

```
Current Price: 45000.50 | Balance: $10000.00
[STRATEGY] Scalping: BUY @ 45000.00 (Confidence: 0.75)
[TRADE] Order placed: buy 10 contracts @ 45000.00
Performance: 15 trades | Win Rate: 66.7% | Total PnL: $235.50
[RL] Training loss: 0.0234 | Epsilon: 0.892
```

## ⚡ Common Commands

```bash
# Run the bot
python run.py

# Run in background (Linux/Mac)
nohup python run.py > bot.log 2>&1 &

# View live logs
tail -f logs/trading_bot.log

# Stop the bot
Ctrl+C
```

## 🎨 Customization

### Enable Only Specific Strategies

Edit `config/config.yaml`:
```yaml
strategies:
  enabled:
    - scalping      # High frequency, quick trades
    # - breakout    # Commented out = disabled
    # - momentum_reversal
    # - fibonacci_retracement
```

### Adjust Risk Level

```yaml
# Conservative
risk:
  risk_per_trade: 0.01  # 1% per trade
  max_leverage: 2

# Moderate (default)
risk:
  risk_per_trade: 0.02  # 2% per trade
  max_leverage: 3

# Aggressive
risk:
  risk_per_trade: 0.03  # 3% per trade
  max_leverage: 5
```

## ✅ Pre-Flight Checklist

Before running:
- [ ] Python 3.8+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] API credentials in `.env` file
- [ ] `sandbox: true` in config.yaml
- [ ] Understand the risks

## 🔥 First-Time Tips

1. **Let it run for 24 hours** in sandbox to see behavior
2. **Check logs regularly** to understand decisions
3. **Win rate around 55-65%** is normal and good
4. **Bot learns over time** - give it at least 100 trades
5. **Start conservative** - you can always increase risk later

## 🆘 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| "API key invalid" | Check credentials in `.env` |
| "No trades executing" | Normal - bot is selective |
| "Module not found" | Run `pip install -r requirements.txt` |
| Bot crashes | Check `logs/trading_bot.log` for errors |

## 📖 Learn More

- **Full setup guide**: See `SETUP.md`
- **Detailed documentation**: See `README.md`
- **Configuration options**: See `config/config.yaml`

## ⚠️ Important Reminders

1. **Sandbox First**: Always test in sandbox before live trading
2. **Start Small**: Use minimal position sizes when going live
3. **Monitor Daily**: Check performance and logs regularly
4. **Set Limits**: Respect your risk management settings
5. **Be Patient**: The bot improves over time through learning

## 🎓 Understanding the AI

The bot uses **Deep Q-Learning** (DQN):
- **Epsilon starts at 1.0**: 100% exploration (random actions)
- **Decays to 0.01**: Gradually shifts to learned behavior
- **Learns from every trade**: Good trades rewarded, bad ones penalized
- **Saves model every 100 trades**: Persistent learning

After ~200 trades, the AI starts showing real intelligence!

## 💡 Next Steps

1. ✅ Run in sandbox for 1 week
2. ✅ Review all trades and performance
3. ✅ Understand why bot makes each decision
4. ✅ Adjust parameters based on results
5. ✅ When ready, switch to live with small sizes

---

**You're all set! Start the bot and watch it learn to trade! 🤖💰**

Questions? Check `README.md` for comprehensive documentation.

Happy trading! 📈
