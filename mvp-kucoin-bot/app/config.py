import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass
class Config:
    kucoin_api_key: str
    kucoin_api_secret: str
    kucoin_api_passphrase: str

    live_trading: bool

    top_n: int
    quote_asset: str
    timeframe: str
    max_bars: int

    risk_per_trade: float
    stop_loss_pct: float
    take_profit_pct: float

    trailing_stop: bool
    trailing_callback: float

    dashboard_port: int


def load_config() -> Config:
    load_dotenv()

    live_trading = os.getenv("LIVE_TRADING", "false").lower() == "true"

    kucoin_api_key = os.getenv("KUCOIN_API_KEY", "")
    kucoin_api_secret = os.getenv("KUCOIN_API_SECRET", "")
    kucoin_api_passphrase = os.getenv("KUCOIN_API_PASSPHRASE", "")

    if live_trading:
        if not kucoin_api_key or not kucoin_api_secret or not kucoin_api_passphrase:
            raise ValueError(
                "LIVE_TRADING=true but API credentials are missing. Set KUCOIN_API_KEY/SECRET/PASSPHRASE."
            )

    top_n = int(os.getenv("TOP_N", "10"))
    quote_asset = os.getenv("QUOTE_ASSET", "USDT")
    timeframe = os.getenv("TIMEFRAME", "1m")
    max_bars = int(os.getenv("MAX_BARS", "300"))

    risk_per_trade = float(os.getenv("RISK_PER_TRADE", "0.02"))
    stop_loss_pct = float(os.getenv("STOP_LOSS_PCT", "0.02"))
    take_profit_pct = float(os.getenv("TAKE_PROFIT_PCT", "0.04"))

    trailing_stop = os.getenv("TRAILING_STOP", "false").lower() == "true"
    trailing_callback = float(os.getenv("TRAILING_CALLBACK", "0.01"))

    dashboard_port = int(os.getenv("DASHBOARD_PORT", "8050"))

    return Config(
        kucoin_api_key=kucoin_api_key,
        kucoin_api_secret=kucoin_api_secret,
        kucoin_api_passphrase=kucoin_api_passphrase,
        live_trading=live_trading,
        top_n=top_n,
        quote_asset=quote_asset,
        timeframe=timeframe,
        max_bars=max_bars,
        risk_per_trade=risk_per_trade,
        stop_loss_pct=stop_loss_pct,
        take_profit_pct=take_profit_pct,
        trailing_stop=trailing_stop,
        trailing_callback=trailing_callback,
        dashboard_port=dashboard_port,
    )
