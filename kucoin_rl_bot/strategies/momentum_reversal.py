from __future__ import annotations

import pandas as pd

from kucoin_rl_bot.indicators.core import add_macd, add_rsi
from kucoin_rl_bot.strategies.base import BaseStrategy, StrategyDecision


class MomentumReversalStrategy(BaseStrategy):
    name = "momentum_reversal"

    def __init__(self, rsi_buy: int = 30, rsi_sell: int = 70) -> None:
        self.rsi_buy = rsi_buy
        self.rsi_sell = rsi_sell

    def decide(self, df: pd.DataFrame) -> StrategyDecision:
        df = add_rsi(df.copy(), period=14)
        df = add_macd(df)
        last = df.iloc[-1]

        price = float(last["close"])
        rsi = float(last["rsi"])
        macd_line = float(last["macd_line"])
        macd_signal = float(last["macd_signal"])

        action = "hold"
        confidence = 0.0
        stop_loss = None
        take_profit = None

        bullish_cross = macd_line > macd_signal and df.iloc[-2]["macd_line"] <= df.iloc[-2]["macd_signal"]
        bearish_cross = macd_line < macd_signal and df.iloc[-2]["macd_line"] >= df.iloc[-2]["macd_signal"]

        if rsi < self.rsi_buy and bullish_cross:
            action = "buy"
            confidence = min(1.0, (self.rsi_buy - rsi) / 30)
            stop_loss = price * 0.995
            take_profit = price * 1.01
        elif rsi > self.rsi_sell and bearish_cross:
            action = "sell"
            confidence = min(1.0, (rsi - self.rsi_sell) / 30)
            stop_loss = price * 1.005
            take_profit = price * 0.99

        return StrategyDecision(action=action, confidence=confidence, stop_loss=stop_loss, take_profit=take_profit, meta={"rsi": rsi})
