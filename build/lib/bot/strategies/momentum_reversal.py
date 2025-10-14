from __future__ import annotations

import pandas as pd

from .base import Signal, Strategy


class MomentumReversalStrategy(Strategy):
    def generate(self, df: pd.DataFrame) -> Signal:
        last = df.iloc[-1]
        if last["rsi"] > 70 and last["close"] > last["bb_high"]:
            return Signal("sell", confidence=0.65)
        if last["rsi"] < 30 and last["close"] < last["bb_low"]:
            return Signal("buy", confidence=0.65)
        return Signal("hold", confidence=0.2)
