"""
Configuration loader from environment variables
"""
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# KuCoin API Credentials
KUCOIN_API_KEY = os.getenv("KUCOIN_API_KEY", "")
KUCOIN_API_SECRET = os.getenv("KUCOIN_API_SECRET", "")
KUCOIN_API_PASSPHRASE = os.getenv("KUCOIN_API_PASSPHRASE", "")

# Trading Mode
LIVE_TRADING = os.getenv("LIVE_TRADING", "false").lower() == "true"

# Symbol Selection
TOP_N = int(os.getenv("TOP_N", "10"))
QUOTE_ASSET = os.getenv("QUOTE_ASSET", "USDT")

# Data Settings
TIMEFRAME = os.getenv("TIMEFRAME", "1m")
MAX_BARS = int(os.getenv("MAX_BARS", "300"))

# Risk Management
RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "0.02"))
STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.02"))
TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "0.04"))

# Trailing Stop
TRAILING_STOP = os.getenv("TRAILING_STOP", "false").lower() == "true"
TRAILING_CALLBACK = float(os.getenv("TRAILING_CALLBACK", "0.01"))

# Dashboard
DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "8050"))

# KuCoin API Base URLs
KUCOIN_FUTURES_BASE_URL = "https://api-futures.kucoin.com"

# Validate credentials if live trading
if LIVE_TRADING:
    if not KUCOIN_API_KEY or not KUCOIN_API_SECRET or not KUCOIN_API_PASSPHRASE:
        raise ValueError(
            "LIVE_TRADING=true requires KUCOIN_API_KEY, KUCOIN_API_SECRET, and KUCOIN_API_PASSPHRASE"
        )
    print("⚠️  LIVE TRADING MODE ENABLED - Real orders will be placed!")
else:
    print("📝 Paper trading mode - No real orders will be placed")

# Print configuration
print(f"Configuration loaded:")
print(f"  Mode: {'LIVE' if LIVE_TRADING else 'PAPER'}")
print(f"  Top symbols: {TOP_N}")
print(f"  Quote asset: {QUOTE_ASSET}")
print(f"  Timeframe: {TIMEFRAME}")
print(f"  Risk per trade: {RISK_PER_TRADE*100}%")
print(f"  Stop loss: {STOP_LOSS_PCT*100}%")
print(f"  Take profit: {TAKE_PROFIT_PCT*100}%")
print(f"  Dashboard port: {DASHBOARD_PORT}")
