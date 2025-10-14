from __future__ import annotations

import pandas as pd

from kucoin_rl_bot.strategies.base import BaseStrategy, StrategyDecision


FIB_LEVELS = [0.236, 0.382, 0.5, 0.618, 0.786]


class FibonacciRetracementStrategy(BaseStrategy):
    name = "fibonacci"

    def __init__(self, lookback: int = 100) -> None:
        self.lookback = lookback

    def decide(self, df: pd.DataFrame) -> StrategyDecision:
        df = df.copy()
        window = df.tail(self.lookback)
        high = float(window["high"].max())
        low = float(window["low"].min())
        price = float(df.iloc[-1]["close"])

        level_prices = {lvl: high - (high - low) * lvl for lvl in FIB_LEVELS}

        action = "hold"
        confidence = 0.0
        stop_loss = None
        take_profit = None

        # Buy when price retraces to 0.618/0.5 and shows a bounce above the level
        if price > level_prices[0.618] and df.iloc[-2]["close"] <= level_prices[0.618]:
            action = "buy"
            confidence = 0.6
            stop_loss = level_prices[0.786]
            take_profit = high
        # Sell when price rejects near 0.382/0.5 from below
        elif price < level_prices[0.382] and df.iloc[-2]["close"] >= level_prices[0.382]:
            action = "sell"
            confidence = 0.6
            stop_loss = level_prices[0.236]
            take_profit = low

        return StrategyDecision(action=action, confidence=confidence, stop_loss=stop_loss, take_profit=take_profit, meta={"levels": level_prices})
