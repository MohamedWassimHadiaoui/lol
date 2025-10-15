from __future__ import annotations
from dataclasses import dataclass
from typing import Tuple

from .config import Config


@dataclass
class RiskManager:
    cfg: Config

    def position_size(self, equity: float, entry: float, stop: float) -> int:
        risk_amount = equity * float(self.cfg.risk_per_trade)
        price_risk = abs(entry - stop)
        if price_risk <= 0:
            return 0
        size = int(max(1, risk_amount / price_risk))
        return size

    def sl_tp(self, entry: float, side: str) -> Tuple[float, float]:
        sl_pct = float(self.cfg.stop_loss_pct)
        tp_pct = float(self.cfg.take_profit_pct)
        if side == "BUY":
            sl = entry * (1 - sl_pct)
            tp = entry * (1 + tp_pct)
        else:
            sl = entry * (1 + sl_pct)
            tp = entry * (1 - tp_pct)
        return sl, tp

    def trailing_stop_price(self, highest: float, lowest: float, side: str) -> float:
        # Simple trailing stop callback based
        cb = float(self.cfg.trailing_callback)
        if side == "BUY":
            return highest * (1 - cb)
        else:
            return lowest * (1 + cb)
