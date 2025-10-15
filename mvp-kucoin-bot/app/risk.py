from dataclasses import dataclass
from typing import Tuple

from .config import Config


@dataclass
class SLTP:
    stop_loss: float
    take_profit: float


def position_size(config: Config, equity: float, entry: float, stop: float) -> int:
    risk_amount = equity * float(config.risk_per_trade)
    per_unit_risk = abs(entry - stop)
    if per_unit_risk <= 0:
        return 0
    size = int(risk_amount / per_unit_risk)
    return max(1, size)


def sl_tp(config: Config, entry: float, side: str) -> SLTP:
    if side == "BUY":
        sl = entry * (1 - float(config.stop_loss_pct))
        tp = entry * (1 + float(config.take_profit_pct))
    else:  # SELL
        sl = entry * (1 + float(config.stop_loss_pct))
        tp = entry * (1 - float(config.take_profit_pct))
    return SLTP(stop_loss=sl, take_profit=tp)


def trailing_stop_update(current_price: float, side: str, current_trailing: float, callback_pct: float) -> float:
    if current_trailing is None:
        return None
    if side == "BUY":
        new_trailing = max(current_trailing, current_price * (1 - callback_pct))
    else:
        new_trailing = min(current_trailing, current_price * (1 + callback_pct))
    return new_trailing
