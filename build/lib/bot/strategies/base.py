from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class Signal:
    action: str  # "buy", "sell", "hold"
    confidence: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


class Strategy:
    def generate(self, df: pd.DataFrame) -> Signal:
        raise NotImplementedError
