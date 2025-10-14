from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import ccxt

from kucoin_rl_bot.config import get_settings


@dataclass
class OrderResult:
    id: Optional[str]
    symbol: str
    side: str
    type: str
    amount: float
    price: Optional[float]
    status: str
    raw: Dict[str, Any]


class KuCoinFuturesClient:
    """Thin wrapper over ccxt for KuCoin Futures with dry-run and sandbox support."""

    def __init__(self, settings=None) -> None:
        self.settings = settings or get_settings()
        self.log = logging.getLogger(self.__class__.__name__)

        exchange_kwargs = {
            "apiKey": self.settings.api_key,
            "secret": self.settings.api_secret,
            "password": self.settings.api_passphrase,
            "enableRateLimit": True,
            "options": {"defaultType": "future"},
        }

        self.exchange = ccxt.kucoinfutures(exchange_kwargs)
        if self.settings.use_sandbox:
            # For KuCoin, sandbox is available for spot; futures sandbox support may vary in ccxt
            # but we still toggle if provided.
            if hasattr(self.exchange, "set_sandbox_mode"):
                self.exchange.set_sandbox_mode(True)

    # ------------------ Market Data ------------------
    async def fetch_ohlcv(self, symbol: str, timeframe: str = "1m", limit: int = 200):
        return await self.exchange.fetch_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)

    def fetch_ohlcv_sync(self, symbol: str, timeframe: str = "1m", limit: int = 200):
        return self.exchange.fetch_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)

    # ------------------ Account/Positions ------------------
    def fetch_balance(self):
        if self.settings.dry_run:
            return {"info": {"dryRun": True}, "total": {"USDT": 10_000}}
        return self.exchange.fetch_balance()

    def set_leverage(self, symbol: str, leverage: float):
        try:
            market = self.exchange.market(symbol)
            return self.exchange.set_leverage(leverage, market["id"], params={})
        except Exception as exc:  # KuCoin may require contract id
            self.log.warning("set_leverage failed: %s", exc)
            return None

    # ------------------ Orders ------------------
    def create_market_order(self, symbol: str, side: str, amount: float, params: Optional[Dict[str, Any]] = None) -> OrderResult:
        params = params or {}
        if self.settings.dry_run:
            order_id = f"dry-{int(time.time()*1000)}"
            self.log.info("DRY RUN: create_market_order %s %s %s", symbol, side, amount)
            return OrderResult(
                id=order_id,
                symbol=symbol,
                side=side,
                type="market",
                amount=amount,
                price=None,
                status="closed",
                raw={"dryRun": True, "params": params},
            )
        o = self.exchange.create_order(symbol=symbol, type="market", side=side, amount=amount, params=params)
        return OrderResult(
            id=o.get("id"),
            symbol=symbol,
            side=side,
            type="market",
            amount=amount,
            price=o.get("price"),
            status=o.get("status", "open"),
            raw=o,
        )

    def create_limit_order(self, symbol: str, side: str, amount: float, price: float, params: Optional[Dict[str, Any]] = None) -> OrderResult:
        params = params or {}
        if self.settings.dry_run:
            order_id = f"dry-{int(time.time()*1000)}"
            self.log.info("DRY RUN: create_limit_order %s %s %s @ %s", symbol, side, amount, price)
            return OrderResult(
                id=order_id,
                symbol=symbol,
                side=side,
                type="limit",
                amount=amount,
                price=price,
                status="open",
                raw={"dryRun": True, "params": params},
            )
        o = self.exchange.create_order(symbol=symbol, type="limit", side=side, amount=amount, price=price, params=params)
        return OrderResult(
            id=o.get("id"),
            symbol=symbol,
            side=side,
            type="limit",
            amount=amount,
            price=price,
            status=o.get("status", "open"),
            raw=o,
        )

    def cancel_order(self, order_id: str, symbol: Optional[str] = None):
        if self.settings.dry_run:
            self.log.info("DRY RUN: cancel_order %s", order_id)
            return {"id": order_id, "status": "canceled", "dryRun": True}
        return self.exchange.cancel_order(id=order_id, symbol=symbol)
