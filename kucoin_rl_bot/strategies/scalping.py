from __future__ import annotations

from typing import Optional

import pandas as pd

from kucoin_rl_bot.indicators.core import add_bbands, add_rsi
from kucoin_rl_bot.strategies.base import BaseStrategy, StrategyDecision


class ScalpingStrategy(BaseStrategy):
    name = "scalping"

    def __init__(self, rsi_period: int = 7, bb_period: int = 20, bb_std: float = 2.0) -> None:
        self.rsi_period = rsi_period
        self.bb_period = bb_period
        self.bb_std = bb_std

    def decide(self, df: pd.DataFrame) -> StrategyDecision:
        df = add_rsi(df.copy(), period=self.rsi_period)
        df = add_bbands(df, period=self.bb_period, num_std=self.bb_std)
        last = df.iloc[-1]

        action = "hold"
        confidence = 0.0
        stop_loss: Optional[float] = None
        take_profit: Optional[float] = None

        price = float(last["close"])
        rsi = float(last["rsi"])
        bb_low = float(last["bb_low"])
        bb_high = float(last["bb_high"])

        if rsi < 30 and price <= bb_low:
            action = "buy"
            confidence = min(1.0, (30 - rsi) / 30)
            stop_loss = price * 0.995
            take_profit = price * 1.005
        elif rsi > 70 and price >= bb_high:
            action = "sell"
            confidence = min(1.0, (rsi - 70) / 30)
            stop_loss = price * 1.005
            take_profit = price * 0.995

        return StrategyDecision(action=action, confidence=confidence, stop_loss=stop_loss, take_profit=take_profit, meta={"rsi": rsi})
