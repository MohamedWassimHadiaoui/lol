from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

import pandas as pd


Action = Literal["buy", "sell", "hold"]


@dataclass
class StrategyDecision:
    action: Action
    confidence: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    meta: dict


class BaseStrategy:
    name: str = "base"

    def decide(self, df: pd.DataFrame) -> StrategyDecision:
        raise NotImplementedError
