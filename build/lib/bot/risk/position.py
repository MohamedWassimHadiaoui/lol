from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PositionSizer:
    balance: float
    risk_per_trade: float

    def compute_position_size(self, entry: float, stop_loss: float, leverage: int) -> float:
        risk_amount = self.balance * self.risk_per_trade
        per_unit_risk = abs(entry - stop_loss)
        if per_unit_risk <= 0:
            return 0.0
        size = (risk_amount / per_unit_risk) * leverage
        return max(size, 0.0)
