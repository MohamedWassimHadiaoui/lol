from typing import Optional
import pandas as pd


class ScalpingMA:
    def __init__(self, fast: int = 3, slow: int = 8, buffer_pct: float = 0.001):
        self.fast = fast
        self.slow = slow
        self.buffer_pct = buffer_pct

    def generate_signal(self, bars: pd.DataFrame) -> Optional[str]:
        if bars is None or len(bars) < max(self.fast, self.slow) + 1:
            return None
        close = bars["close"]
        fast_ma = close.rolling(self.fast).mean()
        slow_ma = close.rolling(self.slow).mean()
        f = float(fast_ma.iloc[-1])
        s = float(slow_ma.iloc[-1])
        if f > s * (1 + self.buffer_pct):
            return "BUY"
        if f < s * (1 - self.buffer_pct):
            return "SELL"
        return None


class Breakout20:
    def __init__(self, lookback: int = 20):
        self.lookback = lookback

    def generate_signal(self, bars: pd.DataFrame) -> Optional[str]:
        if bars is None or len(bars) < self.lookback + 1:
            return None
        highs = bars["high"].iloc[-(self.lookback + 1) : -1]
        lows = bars["low"].iloc[-(self.lookback + 1) : -1]
        prior_close = float(bars["close"].iloc[-2])
        if prior_close > float(highs.max()):
            return "BUY"
        if prior_close < float(lows.min()):
            return "SELL"
        return None


class RSIReversal:
    def __init__(self, period: int = 14, low: float = 30.0, high: float = 70.0):
        self.period = period
        self.low = low
        self.high = high

    @staticmethod
    def _rsi(series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = (delta.clip(lower=0)).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / (loss.replace(0, 1e-9))
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def generate_signal(self, bars: pd.DataFrame) -> Optional[str]:
        if bars is None or len(bars) < self.period + 2:
            return None
        close = bars["close"]
        rsi = self._rsi(close, self.period)
        curr = float(rsi.iloc[-1])
        prev = float(rsi.iloc[-2])
        # Cool-off: avoid immediate opposite flip from previous bar
        # Determine previous bar's signal
        prev_sig = None
        if prev < self.low:
            prev_sig = "BUY"
        elif prev > self.high:
            prev_sig = "SELL"

        if curr < self.low:
            sig = "BUY"
            if prev_sig == "SELL":
                return None
            return sig
        if curr > self.high:
            sig = "SELL"
            if prev_sig == "BUY":
                return None
            return sig
        return None
