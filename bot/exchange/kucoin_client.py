from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import ccxt


@dataclass
class ExchangeClient:
    api_key: Optional[str]
    secret: Optional[str]
    password: Optional[str]
    sandbox: bool

    def build(self) -> ccxt.kucoinfutures:
        exchange = ccxt.kucoinfutures(
            {
                "apiKey": self.api_key or "",
                "secret": self.secret or "",
                "password": self.password or "",
                "enableRateLimit": True,
                "options": {
                    "defaultType": "future",
                },
            }
        )
        # KuCoin Futures does not have a sandbox URL in ccxt; use paper broker instead for testing
        return exchange


class PaperBroker:
    def __init__(self, starting_balance: float = 1000.0):
        self.balance = starting_balance
        self.position_size = 0.0
        self.entry_price = 0.0

    def place_order(self, side: str, price: float, size: float) -> Dict[str, Any]:
        # Simplified market order emulation
        if side == "buy":
            self.position_size += size
            self.entry_price = (
                (self.entry_price * (self.position_size - size) + price * size) / self.position_size
                if self.position_size > 0
                else price
            )
        elif side == "sell":
            self.position_size -= size
        return {"status": "filled", "side": side, "size": size, "price": price}

    def unrealized_pnl(self, last_price: float) -> float:
        return (last_price - self.entry_price) * self.position_size
