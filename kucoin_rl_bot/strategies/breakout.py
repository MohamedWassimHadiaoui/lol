from __future__ import annotations

import pandas as pd

from kucoin_rl_bot.strategies.base import BaseStrategy, StrategyDecision


class BreakoutStrategy(BaseStrategy):
    name = "breakout"

    def __init__(self, window: int = 20, threshold: float = 0.001) -> None:
        self.window = window
        self.threshold = threshold

    def decide(self, df: pd.DataFrame) -> StrategyDecision:
        df = df.copy()
        df["rolling_high"] = df["high"].rolling(self.window).max()
        df["rolling_low"] = df["low"].rolling(self.window).min()
        last = df.iloc[-1]

        price = float(last["close"])
        rh = float(last["rolling_high"])
        rl = float(last["rolling_low"])

        action = "hold"
        confidence = 0.0
        stop_loss = None
        take_profit = None

        if price > rh * (1 + self.threshold):
            action = "buy"
            confidence = min(1.0, (price / rh - 1) / self.threshold)
            stop_loss = rh * 0.995
            take_profit = price * 1.01
        elif price < rl * (1 - self.threshold):
            action = "sell"
            confidence = min(1.0, (1 - price / rl) / self.threshold)
            stop_loss = rl * 1.005
            take_profit = price * 0.99

        return StrategyDecision(action=action, confidence=confidence, stop_loss=stop_loss, take_profit=take_profit, meta={})
