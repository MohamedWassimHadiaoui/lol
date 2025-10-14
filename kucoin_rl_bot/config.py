from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    """Runtime configuration for the trading bot.

    Values are read from environment variables with sensible defaults for development.
    """

    # KuCoin credentials (passphrase is required by KuCoin APIs)
    api_key: Optional[str] = os.getenv("KUCOIN_API_KEY")
    api_secret: Optional[str] = os.getenv("KUCOIN_API_SECRET")
    api_passphrase: Optional[str] = os.getenv("KUCOIN_API_PASSPHRASE")

    # General runtime flags
    use_sandbox: bool = os.getenv("KUCOIN_USE_SANDBOX", "false").lower() == "true"
    dry_run: bool = os.getenv("DRY_RUN", "true").lower() == "true"

    # Trading defaults
    default_symbol: str = os.getenv("DEFAULT_SYMBOL", "BTC/USDT:USDT")
    default_timeframe: str = os.getenv("DEFAULT_TIMEFRAME", "1m")
    default_leverage: float = float(os.getenv("DEFAULT_LEVERAGE", "5"))

    # Risk management
    risk_per_trade: float = float(os.getenv("RISK_PER_TRADE", "0.01"))  # 1% default
    max_concurrent_positions: int = int(os.getenv("MAX_CONCURRENT_POSITIONS", "1"))
    trailing_stop_callback: float = float(os.getenv("TRAILING_STOP_CALLBACK", "0.003"))  # 0.3%

    # RL params (minimal for scaffolding)
    rl_enabled: bool = os.getenv("RL_ENABLED", "false").lower() == "true"
    rl_model_path: Optional[str] = os.getenv("RL_MODEL_PATH")

    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_dir: str = os.getenv("LOG_DIR", "logs")


def get_settings() -> Settings:
    """Helper to create settings; import where needed to avoid circular imports."""
    return Settings()
