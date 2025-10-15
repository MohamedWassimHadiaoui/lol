import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Dict, Optional

import requests

from .config import Config

FUTURES_BASE_URL = "https://api-futures.kucoin.com"


@dataclass
class Position:
    symbol: str
    side: str  # BUY or SELL
    size: int
    entry: float
    stop_loss: float
    take_profit: float
    trailing: Optional[float] = None


class PaperBroker:
    def __init__(self, config: Config):
        self.config = config
        self.cash = 10000.0  # starting paper equity
        self.positions: Dict[str, Position] = {}
        self.realized_pnl = 0.0

    def get_equity(self) -> float:
        return float(self.cash)

    def get_position(self, symbol: str) -> Optional[Position]:
        return self.positions.get(symbol)

    def place_market(self, symbol: str, side: str, size: int, price: float, sl: float, tp: float) -> Position:
        pos = Position(symbol=symbol, side=side, size=size, entry=price, stop_loss=sl, take_profit=tp)
        self.positions[symbol] = pos
        return pos

    def close_position(self, symbol: str, price: float) -> Optional[float]:
        pos = self.positions.pop(symbol, None)
        if not pos:
            return None
        pnl = 0.0
        if pos.side == "BUY":
            pnl = (price - pos.entry) * pos.size
        else:
            pnl = (pos.entry - price) * pos.size
        self.cash += pnl
        self.realized_pnl += pnl
        return pnl


class LiveBroker:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.api_key = config.kucoin_api_key
        self.api_secret = config.kucoin_api_secret
        self.api_passphrase = config.kucoin_api_passphrase

    def _sign(self, method: str, endpoint: str, body: Optional[dict] = None, query: str = ""):
        now = str(int(time.time() * 1000))
        body_str = json.dumps(body) if body else ""
        message = now + method.upper() + endpoint + query + body_str
        signature = base64.b64encode(hmac.new(self.api_secret.encode(), message.encode(), hashlib.sha256).digest()).decode()
        passphrase = base64.b64encode(hmac.new(self.api_secret.encode(), self.api_passphrase.encode(), hashlib.sha256).digest()).decode()
        headers = {
            "KC-API-KEY": self.api_key,
            "KC-API-SIGN": signature,
            "KC-API-TIMESTAMP": now,
            "KC-API-PASSPHRASE": passphrase,
            "KC-API-KEY-VERSION": "2",
            "Content-Type": "application/json",
        }
        return headers

    def _request(self, method: str, path: str, params: Optional[dict] = None, body: Optional[dict] = None):
        query = ""
        if params:
            # Note: for simplicity we let requests handle query string but include empty in signature
            pass
        headers = self._sign(method, path, body, query)
        url = FUTURES_BASE_URL + path
        resp = self.session.request(method, url, params=params, json=body, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def get_equity(self) -> float:
        # Futures account overview
        data = self._request("GET", "/api/v1/account-overview", params={"currency": self.config.quote_asset})
        bal = data.get("data", {}).get("accountEquity", 0)
        return float(bal)

    def get_position(self, symbol: str) -> Optional[Position]:
        data = self._request("GET", "/api/v1/positions", params={"symbol": symbol})
        for it in data.get("data", []):
            if it.get("symbol") == symbol and float(it.get("currentQty", 0)) != 0:
                size = int(abs(float(it.get("currentQty", 0))))
                side = "BUY" if float(it.get("currentQty", 0)) > 0 else "SELL"
                entry = float(it.get("avgEntryPrice", 0))
                return Position(symbol=symbol, side=side, size=size, entry=entry, stop_loss=0, take_profit=0)
        return None

    def place_market(self, symbol: str, side: str, size: int):
        # Place market order
        body = {
            "symbol": symbol,
            "side": "buy" if side == "BUY" else "sell",
            "type": "market",
            "size": size,
            "leverage": "1",
        }
        return self._request("POST", "/api/v1/orders", body=body)

    def close_position(self, symbol: str):
        # Market close by sending opposite side reduceOnly
        pos = self.get_position(symbol)
        if not pos:
            return None
        side = "sell" if pos.side == "BUY" else "buy"
        body = {
            "symbol": symbol,
            "side": side,
            "type": "market",
            "reduceOnly": True,
            "size": pos.size,
        }
        return self._request("POST", "/api/v1/orders", body=body)


def get_broker(config: Config):
    if config.live_trading:
        return LiveBroker(config)
    return PaperBroker(config)
