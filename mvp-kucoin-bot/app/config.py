"""
Configuration management for the KuCoin Futures Trading Bot
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# KuCoin API Configuration
KUCOIN_API_KEY = os.getenv('KUCOIN_API_KEY', '')
KUCOIN_API_SECRET = os.getenv('KUCOIN_API_SECRET', '')
KUCOIN_API_PASSPHRASE = os.getenv('KUCOIN_API_PASSPHRASE', '')
KUCOIN_SANDBOX = os.getenv('KUCOIN_SANDBOX', 'true').lower() == 'true'

# Trading Configuration
LIVE_TRADING = os.getenv('LIVE_TRADING', 'false').lower() == 'true'
TOP_N = int(os.getenv('TOP_N', '10'))
QUOTE_ASSET = os.getenv('QUOTE_ASSET', 'USDT')

# Data Configuration
TIMEFRAME = os.getenv('TIMEFRAME', '1m')
MAX_BARS = int(os.getenv('MAX_BARS', '300'))

# Risk Management
RISK_PER_TRADE = float(os.getenv('RISK_PER_TRADE', '0.02'))
STOP_LOSS_PCT = float(os.getenv('STOP_LOSS_PCT', '0.02'))
TAKE_PROFIT_PCT = float(os.getenv('TAKE_PROFIT_PCT', '0.04'))
TRAILING_STOP = os.getenv('TRAILING_STOP', 'false').lower() == 'true'
TRAILING_CALLBACK = float(os.getenv('TRAILING_CALLBACK', '0.01'))

# Dashboard Configuration
DASHBOARD_PORT = int(os.getenv('DASHBOARD_PORT', '8050'))

# KuCoin API URLs
KUCOIN_BASE_URL = 'https://api-futures.kucoin.com' if not KUCOIN_SANDBOX else 'https://api-sandbox-futures.kucoin.com'

def validate_config():
    """Validate configuration, especially for live trading"""
    if LIVE_TRADING:
        if not all([KUCOIN_API_KEY, KUCOIN_API_SECRET, KUCOIN_API_PASSPHRASE]):
            raise ValueError("Live trading requires KUCOIN_API_KEY, KUCOIN_API_SECRET, and KUCOIN_API_PASSPHRASE")
    
    if TOP_N <= 0:
        raise ValueError("TOP_N must be positive")
    
    if not (0 < RISK_PER_TRADE < 1):
        raise ValueError("RISK_PER_TRADE must be between 0 and 1")
    
    if STOP_LOSS_PCT <= 0 or TAKE_PROFIT_PCT <= 0:
        raise ValueError("STOP_LOSS_PCT and TAKE_PROFIT_PCT must be positive")

    print(f"Configuration loaded:")
    print(f"  Live Trading: {LIVE_TRADING}")
    print(f"  Top N Symbols: {TOP_N}")
    print(f"  Risk per Trade: {RISK_PER_TRADE*100:.1f}%")
    print(f"  Stop Loss: {STOP_LOSS_PCT*100:.1f}%")
    print(f"  Take Profit: {TAKE_PROFIT_PCT*100:.1f}%")
    print(f"  Dashboard Port: {DASHBOARD_PORT}")