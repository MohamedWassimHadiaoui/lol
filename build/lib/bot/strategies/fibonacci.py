from __future__ import annotations

import pandas as pd

from .base import Signal, Strategy


def fib_levels(high: float, low: float) -> dict[str, float]:
    diff = high - low
    return {
        "0.236": high - 0.236 * diff,
        "0.382": high - 0.382 * diff,
        "0.5": high - 0.5 * diff,
        "0.618": high - 0.618 * diff,
        "0.786": high - 0.786 * diff,
    }


class FibonacciRetracementStrategy(Strategy):
    def generate(self, df: pd.DataFrame) -> Signal:
        recent = df.tail(100)
        high = recent["high"].max()
        low = recent["low"].min()
        levels = fib_levels(high, low)
        last_close = recent.iloc[-1]["close"]
        # Naive: buy near 0.618/0.5 retrace in uptrend; sell near 0.382 in downtrend
        if abs(last_close - levels["0.618"]) / last_close < 0.001 or abs(last_close - levels["0.5"]) / last_close < 0.001:
            return Signal("buy", confidence=0.55)
        if abs(last_close - levels["0.382"]) / last_close < 0.001:
            return Signal("sell", confidence=0.55)
        return Signal("hold", confidence=0.2)
