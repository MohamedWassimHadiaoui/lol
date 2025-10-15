from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import pandas as pd


Signal = Optional[str]  # "BUY" | "SELL" | None


def _sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window).mean()


action_BUY = "BUY"
action_SELL = "SELL"


@dataclass
class ScalpingMA:
    fast: int = 3
    slow: int = 8
    buffer: float = 0.001  # 0.1%

    def generate_signal(self, bars: pd.DataFrame) -> Signal:
        if bars is None or len(bars) < max(self.fast, self.slow) + 1:
            return None
        closes = bars["close"].astype(float)
        fast_ma = _sma(closes, self.fast)
        slow_ma = _sma(closes, self.slow)
        if fast_ma.isna().iloc[-1] or slow_ma.isna().iloc[-1]:
            return None
        # Use last closed bar (prev index) vs current? We'll use last available as closed.
        if fast_ma.iloc[-1] > slow_ma.iloc[-1] * (1 + self.buffer):
            return action_BUY
        if fast_ma.iloc[-1] < slow_ma.iloc[-1] * (1 - self.buffer):
            return action_SELL
        return None


@dataclass
class Breakout20:
    lookback: int = 20

    def generate_signal(self, bars: pd.DataFrame) -> Signal:
        if bars is None or len(bars) < self.lookback + 1:
            return None
        highs = bars["high"].astype(float)
        lows = bars["low"].astype(float)
        closes = bars["close"].astype(float)
        prior_close = closes.iloc[-1]
        last20_high = highs.iloc[-(self.lookback + 1):-1].max()
        last20_low = lows.iloc[-(self.lookback + 1):-1].min()
        if prior_close > last20_high:
            return action_BUY
        if prior_close < last20_low:
            return action_SELL
        return None


@dataclass
class RSIReversal:
    period: int = 14
    oversold: float = 30.0
    overbought: float = 70.0

    def _rsi(self, closes: pd.Series, period: int) -> pd.Series:
        delta = closes.diff()
        gain = (delta.where(delta > 0, 0.0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(window=period).mean()
        rs = gain / (loss + 1e-12)
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def generate_signal(self, bars: pd.DataFrame) -> Signal:
        if bars is None or len(bars) < self.period + 2:
            return None
        closes = bars["close"].astype(float)
        rsi_series = self._rsi(closes, self.period)
        if rsi_series.isna().iloc[-1] or rsi_series.isna().iloc[-2]:
            return None
        rsi_prev = rsi_series.iloc[-2]
        rsi_last = rsi_series.iloc[-1]
        # Cool-off: avoid immediate opposite flip (prev bar sign opposite)
        if rsi_last < self.oversold:
            if rsi_prev > self.overbought:  # immediate opposite
                return None
            return action_BUY
        if rsi_last > self.overbought:
            if rsi_prev < self.oversold:  # immediate opposite
                return None
            return action_SELL
        return None
