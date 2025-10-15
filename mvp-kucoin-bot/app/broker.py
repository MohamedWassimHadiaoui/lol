from __future__ import annotations
import time
import hmac
import base64
import hashlib
import json
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import requests

from .config import Config

FUTURES_BASE_URL = "https://api-futures.kucoin.com"


@dataclass
class Position:
    symbol: str
    side: Optional[str] = None  # "BUY" or "SELL"
    size: int = 0
    entry_price: float = 0.0
    sl: Optional[float] = None
    tp: Optional[float] = None
    highest: float = 0.0  # for trailing
    lowest: float = 0.0


class PaperBroker:
    def __init__(self, starting_equity: float = 10000.0):
        self.equity = starting_equity
        self.positions: Dict[str, Position] = {}
        self.realized_pnl = 0.0

    def get_equity(self) -> float:
        return self.equity

    def get_position(self, symbol: str) -> Optional[Position]:
        return self.positions.get(symbol)

    def place_market_order(self, symbol: str, side: str, size: int, price: float) -> Position:
        pos = self.positions.get(symbol)
        if pos and pos.size > 0 and pos.side != side:
            # Closing opposite position first
            self.close_position(symbol, price)
            pos = None
        if not pos or pos.size == 0:
            pos = Position(symbol=symbol, side=side, size=size, entry_price=price, highest=price, lowest=price)
        else:
            # For MVP: do not average; simply ignore pyramiding
            pass
        self.positions[symbol] = pos
        return pos

    def update_unrealized(self, symbol: str, last_price: float) -> float:
        pos = self.positions.get(symbol)
        if not pos or pos.size == 0:
            return 0.0
        if pos.side == "BUY":
            pos.highest = max(pos.highest, last_price)
        else:
            pos.lowest = min(pos.lowest, last_price) if pos.lowest else last_price
        pnl = (last_price - pos.entry_price) * pos.size * (1 if pos.side == "BUY" else -1)
        return pnl

    def close_position(self, symbol: str, price: float) -> Optional[float]:
        pos = self.positions.get(symbol)
        if not pos or pos.size == 0:
            return None
        pnl = (price - pos.entry_price) * pos.size * (1 if pos.side == "BUY" else -1)
        self.realized_pnl += pnl
        self.equity += pnl
        self.positions[symbol] = Position(symbol=symbol)  # reset
        return pnl


def _kucoin_sign(secret: str, timestamp: str, method: str, endpoint: str, query: str, body: str) -> str:
    to_sign = f"{timestamp}{method}{endpoint}{query}{body}"
    mac = hmac.new(secret.encode("utf-8"), to_sign.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(mac).decode()


class LiveBroker:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def _headers(self, method: str, path: str, query: str = "", body: Optional[dict] = None) -> Dict[str, str]:
        ts = str(int(time.time() * 1000))
        body_str = json.dumps(body) if body else ""
        sign = _kucoin_sign(self.cfg.kucoin_api_secret or "", ts, method, path, query, body_str)
        passphrase = base64.b64encode(hmac.new((self.cfg.kucoin_api_secret or "").encode("utf-8"), (self.cfg.kucoin_api_passphrase or "").encode("utf-8"), hashlib.sha256).digest()).decode()
        return {
            "KC-API-KEY": self.cfg.kucoin_api_key or "",
            "KC-API-SIGN": sign,
            "KC-API-TIMESTAMP": ts,
            "KC-API-PASSPHRASE": passphrase,
            "KC-API-KEY-VERSION": "2",
            "Content-Type": "application/json",
        }

    def get_equity(self) -> float:
        # Simplified: get account overview
        path = "/api/v1/account-overview"
        url = f"{FUTURES_BASE_URL}{path}"
        headers = self._headers("GET", path)
        r = requests.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        js = r.json()
        data = js.get("data", {})
        # availableBalance or accountEquity depending on API
        bal = float(data.get("accountEquity", data.get("availableBalance", 0.0)))
        return bal

    def place_market_order(self, symbol: str, side: str, size: int) -> dict:
        path = "/api/v1/orders"
        url = f"{FUTURES_BASE_URL}{path}"
        body = {
            "symbol": symbol,
            "side": "buy" if side == "BUY" else "sell",
            "type": "market",
            "size": str(size),
        }
        headers = self._headers("POST", path, body=body)
        r = requests.post(url, headers=headers, json=body, timeout=10)
        r.raise_for_status()
        return r.json()

    # For MVP, we won't implement full position query/close; live mode is minimal


def get_broker(cfg: Config):
    if cfg.live_trading:
        return LiveBroker(cfg)
    return PaperBroker()
