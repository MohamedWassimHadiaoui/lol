from __future__ import annotations

import time

import ccxt

from bot.utils.config import get_config
from bot.utils.logging import setup_logging, logger
from bot.exchange.kucoin_client import ExchangeClient
from bot.execution.engine import ExecutionConfig, ExecutionEngine
from bot.utils.tradelog import TradeLogger


def main() -> None:
    setup_logging()
    kc_cfg, bot_cfg = get_config()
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
    trade_log = TradeLogger()

    logger.info("Starting bot loop for {}/{}", bot_cfg.symbol, bot_cfg.timeframe)
    while True:
        try:
            result = engine.step()
            logger.info("Signal: {signal}, conf={confidence:.2f}, order={order}", **result)
            order = result.get("order", {})
            trade_log.log(
                {
                    "symbol": bot_cfg.symbol,
                    "action": order.get("side"),
                    "price": order.get("price"),
                    "size": order.get("size"),
                    "stop": order.get("stop"),
                    "take": None,
                    "confidence": result.get("confidence"),
                    "strategy": None,
                }
            )
        except ccxt.RateLimitExceeded as e:
            logger.warning("Rate limit: {}", e)
            time.sleep(5)
        except Exception as e:
            logger.exception("Unhandled error: {}", e)
            time.sleep(2)
        time.sleep(10)


if __name__ == "__main__":
    main()
