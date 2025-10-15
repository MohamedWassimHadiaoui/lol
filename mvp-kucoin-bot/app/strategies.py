"""
Trading strategies: ScalpingMA, Breakout20, RSIReversal
"""
from typing import List, Optional
import numpy as np


class ScalpingMA:
    """
    Scalping strategy using fast (3) and slow (8) moving average crossover.
    BUY when fast > slow with 0.1% buffer
    SELL when fast < slow with 0.1% buffer
    """
    
    def __init__(self, fast_period: int = 3, slow_period: int = 8, buffer_pct: float = 0.001):
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.buffer_pct = buffer_pct
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        """
        Generate signal from OHLCV bars.
        bars: list of [ts, o, h, l, c, v]
        Returns: "BUY", "SELL", or None
        """
        if len(bars) < self.slow_period:
            return None
        
        closes = [bar[4] for bar in bars]
        
        # Calculate simple moving averages
        fast_ma = np.mean(closes[-self.fast_period:])
        slow_ma = np.mean(closes[-self.slow_period:])
        
        # Apply buffer to avoid noise
        if fast_ma > slow_ma * (1 + self.buffer_pct):
            return "BUY"
        elif fast_ma < slow_ma * (1 - self.buffer_pct):
            return "SELL"
        
        return None


class Breakout20:
    """
    Breakout strategy using 20-bar high/low range.
    BUY if previous close > highest high of last 20 bars
    SELL if previous close < lowest low of last 20 bars
    """
    
    def __init__(self, period: int = 20):
        self.period = period
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        """
        Generate signal from OHLCV bars.
        bars: list of [ts, o, h, l, c, v]
        Returns: "BUY", "SELL", or None
        """
        if len(bars) < self.period + 1:
            return None
        
        # Use the prior closed bar (not the current one)
        prior_close = bars[-2][4]  # Close of the bar before the last
        
        # Get the range excluding the last bar
        range_bars = bars[-(self.period + 1):-1]
        
        highs = [bar[2] for bar in range_bars]
        lows = [bar[3] for bar in range_bars]
        
        highest_high = max(highs)
        lowest_low = min(lows)
        
        if prior_close > highest_high:
            return "BUY"
        elif prior_close < lowest_low:
            return "SELL"
        
        return None


class RSIReversal:
    """
    RSI reversal strategy using RSI(14).
    BUY when RSI < 30 (oversold)
    SELL when RSI > 70 (overbought)
    Includes cool-off to avoid immediate flip-flops
    """
    
    def __init__(self, period: int = 14, oversold: float = 30, overbought: float = 70):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self.last_signal = None
        self.cooloff_bars = 0
    
    def calculate_rsi(self, closes: List[float]) -> float:
        """Calculate RSI"""
        if len(closes) < self.period + 1:
            return 50.0  # Neutral
        
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-self.period:])
        avg_loss = np.mean(losses[-self.period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        """
        Generate signal from OHLCV bars.
        bars: list of [ts, o, h, l, c, v]
        Returns: "BUY", "SELL", or None
        """
        if len(bars) < self.period + 1:
            return None
        
        closes = [bar[4] for bar in bars]
        rsi = self.calculate_rsi(closes)
        
        # Cool-off mechanism: wait a few bars before opposite signal
        if self.cooloff_bars > 0:
            self.cooloff_bars -= 1
            return None
        
        signal = None
        
        if rsi < self.oversold:
            signal = "BUY"
        elif rsi > self.overbought:
            signal = "SELL"
        
        # Apply cool-off if signal changes
        if signal and signal != self.last_signal:
            self.last_signal = signal
            self.cooloff_bars = 2  # Wait 2 bars before opposite signal
            return signal
        
        return None


def get_all_strategies():
    """Return instances of all strategies"""
    return {
        "ScalpingMA": ScalpingMA(),
        "Breakout20": Breakout20(),
        "RSIReversal": RSIReversal()
    }
