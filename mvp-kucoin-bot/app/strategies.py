"""
Trading strategies for the KuCoin Futures Bot
"""
import numpy as np
from typing import List, Optional, Dict
from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    """Base class for all trading strategies"""
    
    def __init__(self, name: str):
        self.name = name
        self.last_signal = None
        self.last_signal_time = 0
    
    @abstractmethod
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        """
        Generate trading signal from OHLCV bars
        Args:
            bars: List of [timestamp, open, high, low, close, volume]
        Returns:
            "BUY", "SELL", or None
        """
        pass
    
    def _get_closes(self, bars: List[List]) -> np.ndarray:
        """Extract close prices from bars"""
        if not bars:
            return np.array([])
        return np.array([bar[4] for bar in bars])
    
    def _get_highs(self, bars: List[List]) -> np.ndarray:
        """Extract high prices from bars"""
        if not bars:
            return np.array([])
        return np.array([bar[2] for bar in bars])
    
    def _get_lows(self, bars: List[List]) -> np.ndarray:
        """Extract low prices from bars"""
        if not bars:
            return np.array([])
        return np.array([bar[3] for bar in bars])
    
    def _simple_ma(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate simple moving average"""
        if len(prices) < period:
            return np.array([])
        
        ma = np.full(len(prices), np.nan)
        for i in range(period - 1, len(prices)):
            ma[i] = np.mean(prices[i - period + 1:i + 1])
        
        return ma
    
    def _rsi(self, prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate RSI indicator"""
        if len(prices) < period + 1:
            return np.array([])
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gains = np.full(len(prices), np.nan)
        avg_losses = np.full(len(prices), np.nan)
        
        # Initial averages
        avg_gains[period] = np.mean(gains[:period])
        avg_losses[period] = np.mean(losses[:period])
        
        # Smoothed averages
        for i in range(period + 1, len(prices)):
            avg_gains[i] = (avg_gains[i-1] * (period - 1) + gains[i-1]) / period
            avg_losses[i] = (avg_losses[i-1] * (period - 1) + losses[i-1]) / period
        
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        
        return rsi

class ScalpingMA(BaseStrategy):
    """
    Scalping strategy using fast/slow MA crossover
    Fast MA: 3 periods, Slow MA: 8 periods
    """
    
    def __init__(self):
        super().__init__("ScalpingMA")
        self.fast_period = 3
        self.slow_period = 8
        self.buffer_pct = 0.001  # 0.1% buffer to avoid noise
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        if len(bars) < self.slow_period:
            return None
        
        closes = self._get_closes(bars)
        fast_ma = self._simple_ma(closes, self.fast_period)
        slow_ma = self._simple_ma(closes, self.slow_period)
        
        if len(fast_ma) < 2 or len(slow_ma) < 2:
            return None
        
        # Current and previous values
        fast_curr, fast_prev = fast_ma[-1], fast_ma[-2]
        slow_curr, slow_prev = slow_ma[-1], slow_ma[-2]
        
        # Check for crossover with buffer
        buffer = slow_curr * self.buffer_pct
        
        # BUY: fast crosses above slow
        if fast_prev <= slow_prev and fast_curr > (slow_curr + buffer):
            return "BUY"
        
        # SELL: fast crosses below slow
        if fast_prev >= slow_prev and fast_curr < (slow_curr - buffer):
            return "SELL"
        
        return None

class Breakout20(BaseStrategy):
    """
    Breakout strategy using 20-period high/low range
    """
    
    def __init__(self):
        super().__init__("Breakout20")
        self.lookback_period = 20
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        if len(bars) < self.lookback_period + 1:
            return None
        
        # Use completed bars only (exclude current bar)
        completed_bars = bars[:-1]
        if len(completed_bars) < self.lookback_period:
            return None
        
        closes = self._get_closes(completed_bars)
        highs = self._get_highs(completed_bars)
        lows = self._get_lows(completed_bars)
        
        # Last completed bar
        last_close = closes[-1]
        
        # 20-period range (excluding the last bar)
        range_highs = highs[-self.lookback_period-1:-1]
        range_lows = lows[-self.lookback_period-1:-1]
        
        if len(range_highs) < self.lookback_period or len(range_lows) < self.lookback_period:
            return None
        
        max_high = np.max(range_highs)
        min_low = np.min(range_lows)
        
        # BUY: close above 20-period high
        if last_close > max_high:
            return "BUY"
        
        # SELL: close below 20-period low
        if last_close < min_low:
            return "SELL"
        
        return None

class RSIReversal(BaseStrategy):
    """
    RSI reversal strategy with cooldown
    RSI < 30: BUY (oversold)
    RSI > 70: SELL (overbought)
    """
    
    def __init__(self):
        super().__init__("RSIReversal")
        self.rsi_period = 14
        self.oversold_level = 30
        self.overbought_level = 70
        self.cooldown_bars = 3  # Prevent immediate opposite signals
        self.last_signal_bar = -999
    
    def generate_signal(self, bars: List[List]) -> Optional[str]:
        if len(bars) < self.rsi_period + 1:
            return None
        
        closes = self._get_closes(bars)
        rsi = self._rsi(closes, self.rsi_period)
        
        if len(rsi) == 0 or np.isnan(rsi[-1]):
            return None
        
        current_rsi = rsi[-1]
        current_bar = len(bars) - 1
        
        # Cooldown check
        if current_bar - self.last_signal_bar < self.cooldown_bars:
            return None
        
        signal = None
        
        # BUY: RSI oversold
        if current_rsi < self.oversold_level:
            signal = "BUY"
        
        # SELL: RSI overbought
        elif current_rsi > self.overbought_level:
            signal = "SELL"
        
        if signal:
            self.last_signal_bar = current_bar
        
        return signal

class StrategyManager:
    """Manages multiple strategies and combines their signals"""
    
    def __init__(self):
        self.strategies = {
            'scalping': ScalpingMA(),
            'breakout': Breakout20(),
            'rsi_reversal': RSIReversal()
        }
    
    def get_all_signals(self, bars: List[List]) -> Dict[str, Optional[str]]:
        """Get signals from all strategies"""
        signals = {}
        for name, strategy in self.strategies.items():
            try:
                signal = strategy.generate_signal(bars)
                signals[name] = signal
            except Exception as e:
                print(f"Error in strategy {name}: {e}")
                signals[name] = None
        
        return signals
    
    def get_consensus_signal(self, bars: List[List]) -> Optional[str]:
        """
        Get consensus signal from all strategies
        Simple majority voting
        """
        signals = self.get_all_signals(bars)
        
        buy_votes = sum(1 for signal in signals.values() if signal == "BUY")
        sell_votes = sum(1 for signal in signals.values() if signal == "SELL")
        
        if buy_votes > sell_votes:
            return "BUY"
        elif sell_votes > buy_votes:
            return "SELL"
        
        return None

# Global instance
strategy_manager = StrategyManager()