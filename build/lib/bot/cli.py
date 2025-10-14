from __future__ import annotations

import time
from typing import Optional

import ccxt
import typer

from .utils.config import get_config
from .utils.logging import setup_logging, logger
from .exchange.kucoin_client import ExchangeClient
from .execution.engine import ExecutionConfig, ExecutionEngine

app = typer.Typer(add_completion=False)


@app.command()
def run(paper: Optional[bool] = None, symbol: Optional[str] = None, timeframe: Optional[str] = None):
    setup_logging()
    kc_cfg, bot_cfg = get_config()
    if paper is not None:
        bot_cfg.paper_trading = paper
    if symbol is not None:
        bot_cfg.symbol = symbol
    if timeframe is not None:
        bot_cfg.timeframe = timeframe

    exchange = ExchangeClient(
        api_key=kc_cfg.api_key,
        secret=kc_cfg.api_secret,
        password=kc_cfg.api_passphrase,
        sandbox=kc_cfg.is_sandbox,
    ).build()

    config = ExecutionConfig(
        symbol=bot_cfg.symbol,
        timeframe=bot_cfg.timeframe,
        base_ccy=bot_cfg.base_currency,
        leverage=bot_cfg.leverage,
        risk_per_trade=bot_cfg.max_risk_per_trade,
        paper=bot_cfg.paper_trading,
    )
    engine = ExecutionEngine(exchange, config)

    logger.info("Starting bot loop for {}/{} (paper={})", bot_cfg.symbol, bot_cfg.timeframe, bot_cfg.paper_trading)
    while True:
        try:
            result = engine.step()
            logger.info("Signal: {signal}, conf={confidence:.2f}, order={order}", **result)
        except ccxt.RateLimitExceeded as e:
            logger.warning("Rate limit: {}", e)
            time.sleep(5)
        except Exception as e:
            logger.exception("Unhandled error: {}", e)
            time.sleep(2)
        time.sleep(10)


if __name__ == "__main__":
    app()
