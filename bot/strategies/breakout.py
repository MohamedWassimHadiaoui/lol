from __future__ import annotations

import pandas as pd

from .base import Signal, Strategy


class BreakoutStrategy(Strategy):
    def generate(self, df: pd.DataFrame) -> Signal:
        recent = df.tail(20)
        high_break = recent["high"].max()
        low_break = recent["low"].min()
        last = df.iloc[-1]
        if last["close"] > high_break:
            return Signal("buy", confidence=0.7)
        if last["close"] < low_break:
            return Signal("sell", confidence=0.7)
        return Signal("hold", confidence=0.2)
