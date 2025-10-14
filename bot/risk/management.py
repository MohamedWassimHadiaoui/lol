from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class RiskParams:
    max_risk_per_trade: float
    trailing_pct: float = 0.003  # 0.3%
    take_profit_rr: float = 2.0  # reward:risk target


class RiskManager:
    def __init__(self, balance: float, params: RiskParams):
        self.balance = balance
        self.params = params
        self.max_favorable_price: Optional[float] = None

    def initial_stop(self, entry: float, band_price: float, side: str) -> float:
        if side == "buy":
            return min(band_price, entry * (1 - self.params.trailing_pct))
        else:
            return max(band_price, entry * (1 + self.params.trailing_pct))

    def trailing_stop(self, current_price: float, side: str) -> Optional[float]:
        if self.max_favorable_price is None:
            self.max_favorable_price = current_price
            return None
        if side == "buy":
            if current_price > self.max_favorable_price:
                self.max_favorable_price = current_price
            return self.max_favorable_price * (1 - self.params.trailing_pct)
        else:
            if current_price < self.max_favorable_price:
                self.max_favorable_price = current_price
            return self.max_favorable_price * (1 + self.params.trailing_pct)

    def take_profit(self, entry: float, stop: float, side: str) -> float:
        risk_per_unit = abs(entry - stop)
        target = entry + self.params.take_profit_rr * risk_per_unit * (1 if side == "buy" else -1)
        return target
