"""Configuration management for the trading bot."""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class with environment variable loading and validation."""
    
    def __init__(self):
        # KuCoin API Configuration
        self.KUCOIN_API_KEY = os.getenv('KUCOIN_API_KEY', '')
        self.KUCOIN_API_SECRET = os.getenv('KUCOIN_API_SECRET', '')
        self.KUCOIN_API_PASSPHRASE = os.getenv('KUCOIN_API_PASSPHRASE', '')
        
        # Trading Configuration
        self.LIVE_TRADING = os.getenv('LIVE_TRADING', 'false').lower() == 'true'
        self.TOP_N = int(os.getenv('TOP_N', '10'))
        self.QUOTE_ASSET = os.getenv('QUOTE_ASSET', 'USDT')
        self.TIMEFRAME = os.getenv('TIMEFRAME', '1m')
        self.MAX_BARS = int(os.getenv('MAX_BARS', '300'))
        
        # Risk Management
        self.RISK_PER_TRADE = float(os.getenv('RISK_PER_TRADE', '0.02'))
        self.STOP_LOSS_PCT = float(os.getenv('STOP_LOSS_PCT', '0.02'))
        self.TAKE_PROFIT_PCT = float(os.getenv('TAKE_PROFIT_PCT', '0.04'))
        self.TRAILING_STOP = os.getenv('TRAILING_STOP', 'false').lower() == 'true'
        self.TRAILING_CALLBACK = float(os.getenv('TRAILING_CALLBACK', '0.01'))
        
        # Dashboard
        self.DASHBOARD_PORT = int(os.getenv('DASHBOARD_PORT', '8050'))
        
        # KuCoin API URLs
        self.KUCOIN_BASE_URL = 'https://api-futures.kucoin.com'
        self.KUCOIN_SANDBOX_URL = 'https://api-sandbox-futures.kucoin.com'
        
        # RL Agent Configuration
        self.RL_STATE_SIZE = 5  # last_return, 3_strategy_signals, position_flag
        self.RL_ACTION_SIZE = 3  # HOLD, BUY, SELL
        self.RL_HIDDEN_SIZE = 32
        self.RL_LEARNING_RATE = 0.001
        self.RL_MEMORY_SIZE = 5000
        self.RL_BATCH_SIZE = 32
        self.RL_EPSILON_START = 1.0
        self.RL_EPSILON_END = 0.1
        self.RL_EPSILON_DECAY = 0.995
        self.RL_TARGET_UPDATE = 200
        
        # Data Configuration
        self.POLL_INTERVAL = 0.5  # seconds between symbol requests
        self.DASHBOARD_REFRESH = 2  # seconds between dashboard updates
        
        # Validate configuration
        self._validate()
    
    def _validate(self):
        """Validate configuration parameters."""
        if self.LIVE_TRADING:
            if not all([self.KUCOIN_API_KEY, self.KUCOIN_API_SECRET, self.KUCOIN_API_PASSPHRASE]):
                raise ValueError("Live trading requires KuCoin API credentials")
        
        if self.TOP_N <= 0:
            raise ValueError("TOP_N must be positive")
        
        if not 0 < self.RISK_PER_TRADE <= 1:
            raise ValueError("RISK_PER_TRADE must be between 0 and 1")
        
        if not 0 < self.STOP_LOSS_PCT <= 1:
            raise ValueError("STOP_LOSS_PCT must be between 0 and 1")
        
        if not 0 < self.TAKE_PROFIT_PCT <= 1:
            raise ValueError("TAKE_PROFIT_PCT must be between 0 and 1")
    
    @property
    def kucoin_url(self):
        """Get the appropriate KuCoin API URL."""
        return self.KUCOIN_SANDBOX_URL if not self.LIVE_TRADING else self.KUCOIN_BASE_URL

# Global config instance
config = Config()