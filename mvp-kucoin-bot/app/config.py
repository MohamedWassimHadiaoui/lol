import os
from dataclasses import dataclass
from dotenv import load_dotenv


def _str_to_bool(val: str, default: bool = False) -> bool:
    if val is None:
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class Config:
    kucoin_api_key: str | None
    kucoin_api_secret: str | None
    kucoin_api_passphrase: str | None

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
    load_dotenv(override=False)

    kucoin_api_key = os.getenv("KUCOIN_API_KEY")
    kucoin_api_secret = os.getenv("KUCOIN_API_SECRET")
    kucoin_api_passphrase = os.getenv("KUCOIN_API_PASSPHRASE")

    live_trading = _str_to_bool(os.getenv("LIVE_TRADING", "false"), default=False)

    top_n = int(os.getenv("TOP_N", "10"))
    quote_asset = os.getenv("QUOTE_ASSET", "USDT").upper()
    timeframe = os.getenv("TIMEFRAME", "1m")
    max_bars = int(os.getenv("MAX_BARS", "300"))

    risk_per_trade = float(os.getenv("RISK_PER_TRADE", "0.02"))
    stop_loss_pct = float(os.getenv("STOP_LOSS_PCT", "0.02"))
    take_profit_pct = float(os.getenv("TAKE_PROFIT_PCT", "0.04"))
    trailing_stop = _str_to_bool(os.getenv("TRAILING_STOP", "false"), default=False)
    trailing_callback = float(os.getenv("TRAILING_CALLBACK", "0.01"))

    dashboard_port = int(os.getenv("DASHBOARD_PORT", "8050"))

    if live_trading:
        missing = []
        if not kucoin_api_key:
            missing.append("KUCOIN_API_KEY")
        if not kucoin_api_secret:
            missing.append("KUCOIN_API_SECRET")
        if not kucoin_api_passphrase:
            missing.append("KUCOIN_API_PASSPHRASE")
        if missing:
            raise ValueError(
                f"LIVE_TRADING enabled but missing credentials: {', '.join(missing)}"
            )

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
