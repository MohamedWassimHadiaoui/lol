from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import ccxt


@dataclass
class OrderResult:
    status: str
    side: str
    amount: float
    price: Optional[float]
    raw: Dict[str, Any]


class Broker:
    def place_market(self, symbol: str, side: str, amount: float, price: Optional[float] = None) -> OrderResult:  # noqa: D401
        raise NotImplementedError

    def get_balance(self, currency: str) -> Optional[float]:
        return None


class CcxtBroker(Broker):
    def __init__(self, exchange: ccxt.Exchange, leverage: int = 1):
        self.exchange = exchange
        self.leverage = leverage

    def place_market(self, symbol: str, side: str, amount: float, price: Optional[float] = None) -> OrderResult:
        params = {"leverage": self.leverage}
        order = self.exchange.create_order(symbol=symbol, type="market", side=side, amount=amount, params=params)
        filled_price = order.get("average") or order.get("price")
        return OrderResult(status=order.get("status", "filled"), side=side, amount=amount, price=filled_price, raw=order)

    def get_balance(self, currency: str) -> Optional[float]:
        try:
            bal = self.exchange.fetch_balance()
            total = bal.get("total", {}).get(currency)
            return float(total) if total is not None else None
        except Exception:
            return None


class SimplePaperBroker(Broker):
    def __init__(self, starting_balance: float = 1000.0):
        self.balance = starting_balance
        self.position_size = 0.0
        self.entry_price: Optional[float] = None

    def place_market(self, symbol: str, side: str, amount: float, price: Optional[float] = None) -> OrderResult:
        if price is None:
            raise ValueError("Paper broker requires current price")
        if side == "buy":
            # Simple long-only emulation
            if self.entry_price is None:
                self.entry_price = price
            self.position_size += amount
        elif side == "sell":
            if self.entry_price is not None and self.position_size > 0:
                pnl = (price - self.entry_price) * self.position_size
                self.balance += pnl
                self.position_size = max(0.0, self.position_size - amount)
                if self.position_size == 0:
                    self.entry_price = None
        return OrderResult(status="filled", side=side, amount=amount, price=price, raw={})

    def get_balance(self, currency: str) -> Optional[float]:
        return self.balance
