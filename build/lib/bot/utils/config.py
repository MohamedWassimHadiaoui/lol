from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class KuCoinConfig:
    api_key: Optional[str] = os.getenv("KUCOIN_API_KEY")
    api_secret: Optional[str] = os.getenv("KUCOIN_API_SECRET")
    api_passphrase: Optional[str] = os.getenv("KUCOIN_API_PASSPHRASE")
    is_sandbox: bool = os.getenv("KUCOIN_SANDBOX", "false").lower() == "true"


@dataclass
class BotConfig:
    symbol: str = os.getenv("SYMBOL", "BTC/USDT:USDT")
    timeframe: str = os.getenv("TIMEFRAME", "1m")
    base_currency: str = os.getenv("BASE_CCY", "USDT")
    max_risk_per_trade: float = float(os.getenv("RISK_PER_TRADE", 0.01))
    leverage: int = int(os.getenv("LEVERAGE", 5))
    paper_trading: bool = os.getenv("PAPER", "true").lower() == "true"
    use_websocket: bool = os.getenv("USE_WS", "false").lower() == "true"


def get_config() -> tuple[KuCoinConfig, BotConfig]:
    return KuCoinConfig(), BotConfig()
