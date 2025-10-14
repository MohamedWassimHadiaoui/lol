from __future__ import annotations

import pandas as pd

from .base import Signal, Strategy


class ScalpingStrategy(Strategy):
    def generate(self, df: pd.DataFrame) -> Signal:
        last = df.iloc[-1]
        prev = df.iloc[-2]
        # Simple micro-momentum on MACD histogram and BB
        if last["macd_hist"] > 0 and last["close"] > last["bb_mid"] and prev["macd_hist"] <= 0:
            return Signal("buy", confidence=0.6)
        if last["macd_hist"] < 0 and last["close"] < last["bb_mid"] and prev["macd_hist"] >= 0:
            return Signal("sell", confidence=0.6)
        return Signal("hold", confidence=0.2)
