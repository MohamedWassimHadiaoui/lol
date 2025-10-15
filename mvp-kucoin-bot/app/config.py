"""Configuration management for the trading bot."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class with environment variable loading and validation."""
    
    # KuCoin API Configuration
    KUCOIN_API_KEY = os.getenv('KUCOIN_API_KEY', '')
    KUCOIN_API_SECRET = os.getenv('KUCOIN_API_SECRET', '')
    KUCOIN_API_PASSPHRASE = os.getenv('KUCOIN_API_PASSPHRASE', '')
    
    # Trading Configuration
    LIVE_TRADING = os.getenv('LIVE_TRADING', 'false').lower() == 'true'
    TOP_N = int(os.getenv('TOP_N', '10'))
    QUOTE_ASSET = os.getenv('QUOTE_ASSET', 'USDT')
    TIMEFRAME = os.getenv('TIMEFRAME', '1m')
    MAX_BARS = int(os.getenv('MAX_BARS', '300'))
    
    # Risk Management
    RISK_PER_TRADE = float(os.getenv('RISK_PER_TRADE', '0.02'))
    STOP_LOSS_PCT = float(os.getenv('STOP_LOSS_PCT', '0.02'))
    TAKE_PROFIT_PCT = float(os.getenv('TAKE_PROFIT_PCT', '0.04'))
    TRAILING_STOP = os.getenv('TRAILING_STOP', 'false').lower() == 'true'
    TRAILING_CALLBACK = float(os.getenv('TRAILING_CALLBACK', '0.01'))
    
    # Dashboard
    DASHBOARD_PORT = int(os.getenv('DASHBOARD_PORT', '8050'))
    
    # KuCoin API URLs
    KUCOIN_BASE_URL = 'https://api-futures.kucoin.com'
    
    # RL Agent Configuration
    DQN_HIDDEN_SIZE = 32
    DQN_REPLAY_BUFFER_SIZE = 5000
    DQN_BATCH_SIZE = 32
    DQN_TARGET_UPDATE = 200
    DQN_EPSILON_START = 1.0
    DQN_EPSILON_MIN = 0.1
    DQN_EPSILON_DECAY = 0.995
    
    @classmethod
    def validate(cls):
        """Validate configuration, especially for live trading."""
        if cls.LIVE_TRADING:
            if not all([cls.KUCOIN_API_KEY, cls.KUCOIN_API_SECRET, cls.KUCOIN_API_PASSPHRASE]):
                raise ValueError("Live trading requires valid KuCoin API credentials")
        
        if cls.RISK_PER_TRADE <= 0 or cls.RISK_PER_TRADE > 0.1:
            raise ValueError("RISK_PER_TRADE should be between 0 and 0.1 (0-10%)")
        
        if cls.TOP_N <= 0 or cls.TOP_N > 50:
            raise ValueError("TOP_N should be between 1 and 50")
    
    @classmethod
    def get_summary(cls):
        """Get a summary of current configuration."""
        return {
            'live_trading': cls.LIVE_TRADING,
            'top_n': cls.TOP_N,
            'quote_asset': cls.QUOTE_ASSET,
            'timeframe': cls.TIMEFRAME,
            'max_bars': cls.MAX_BARS,
            'risk_per_trade': cls.RISK_PER_TRADE,
            'stop_loss_pct': cls.STOP_LOSS_PCT,
            'take_profit_pct': cls.TAKE_PROFIT_PCT,
            'trailing_stop': cls.TRAILING_STOP,
            'dashboard_port': cls.DASHBOARD_PORT
        }