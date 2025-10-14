"""
Configuration management for the AI Trading Bot
"""
import os
from typing import Optional
from pydantic import BaseSettings, Field
from dotenv import load_dotenv

load_dotenv()


class KuCoinConfig(BaseSettings):
    """KuCoin API configuration"""
    api_key: str = Field(..., env="KUCOIN_API_KEY")
    secret_key: str = Field(..., env="KUCOIN_SECRET_KEY")
    passphrase: str = Field(..., env="KUCOIN_PASSPHRASE")
    sandbox: bool = Field(True, env="KUCOIN_SANDBOX")
    
    class Config:
        env_prefix = "KUCOIN_"


class TradingConfig(BaseSettings):
    """Trading configuration"""
    symbol: str = Field("BTC/USDT", env="TRADING_SYMBOL")
    initial_balance: float = Field(1000.0, env="INITIAL_BALANCE")
    risk_per_trade: float = Field(0.02, env="RISK_PER_TRADE")
    max_position_size: float = Field(0.1, env="MAX_POSITION_SIZE")
    stop_loss_percentage: float = Field(0.02, env="STOP_LOSS_PERCENTAGE")
    take_profit_percentage: float = Field(0.04, env="TAKE_PROFIT_PERCENTAGE")
    
    class Config:
        env_prefix = "TRADING_"


class MLConfig(BaseSettings):
    """Machine Learning configuration"""
    model_save_path: str = Field("models/", env="MODEL_SAVE_PATH")
    training_episodes: int = Field(1000, env="TRAINING_EPISODES")
    batch_size: int = Field(32, env="BATCH_SIZE")
    learning_rate: float = Field(0.001, env="LEARNING_RATE")
    epsilon_decay: float = Field(0.995, env="EPSILON_DECAY")
    memory_size: int = Field(10000, env="MEMORY_SIZE")
    
    class Config:
        env_prefix = "ML_"


class LoggingConfig(BaseSettings):
    """Logging configuration"""
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_file: str = Field("logs/trading_bot.log", env="LOG_FILE")
    enable_prometheus: bool = Field(False, env="ENABLE_PROMETHEUS")
    prometheus_port: int = Field(8000, env="PROMETHEUS_PORT")
    
    class Config:
        env_prefix = "LOG_"


class Settings:
    """Main settings class that combines all configurations"""
    
    def __init__(self):
        self.kucoin = KuCoinConfig()
        self.trading = TradingConfig()
        self.ml = MLConfig()
        self.logging = LoggingConfig()


# Global settings instance
settings = Settings()