"""Trading strategies for the AI trading bot."""

import numpy as np
from typing import List, Optional, Dict
import logging

logger = logging.getLogger(__name__)

class BaseStrategy:
    """Base class for all trading strategies."""
    
    def __init__(self, name: str):
        self.name = name
        self.last_signal = None
        self.signal_count = 0
    
    def generate_signal(self, bars: List) -> Optional[str]:
        """Generate trading signal based on bars data.
        
        Args:
            bars: List of [timestamp, open, high, low, close, volume]
            
        Returns:
            "BUY", "SELL", or None
        """
        raise NotImplementedError
    
    def get_closes(self, bars: List) -> List[float]:
        """Extract close prices from bars."""
        return [bar[4] for bar in bars]
    
    def get_highs(self, bars: List) -> List[float]:
        """Extract high prices from bars."""
        return [bar[2] for bar in bars]
    
    def get_lows(self, bars: List) -> List[float]:
        """Extract low prices from bars."""
        return [bar[3] for bar in bars]


class ScalpingMA(BaseStrategy):
    """Scalping strategy using fast/slow moving average crossover."""
    
    def __init__(self, fast_period: int = 3, slow_period: int = 8, buffer: float = 0.001):
        super().__init__("ScalpingMA")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.buffer = buffer  # 0.1% buffer to avoid whipsaws
    
    def generate_signal(self, bars: List) -> Optional[str]:
        """Generate signal based on MA crossover with buffer."""
        if len(bars) < self.slow_period + 1:
            return None
        
        closes = self.get_closes(bars)
        
        # Calculate moving averages
        fast_ma = np.mean(closes[-self.fast_period:])
        slow_ma = np.mean(closes[-self.slow_period:])
        
        # Previous values for crossover detection
        if len(closes) < self.slow_period + 2:
            return None
            
        prev_fast_ma = np.mean(closes[-(self.fast_period + 1):-1])
        prev_slow_ma = np.mean(closes[-(self.slow_period + 1):-1])
        
        # Check for crossover with buffer
        if (prev_fast_ma <= prev_slow_ma and 
            fast_ma > slow_ma * (1 + self.buffer)):
            self.last_signal = "BUY"
            self.signal_count += 1
            logger.debug(f"ScalpingMA BUY signal: fast={fast_ma:.4f}, slow={slow_ma:.4f}")
            return "BUY"
            
        elif (prev_fast_ma >= prev_slow_ma and 
              fast_ma < slow_ma * (1 - self.buffer)):
            self.last_signal = "SELL"
            self.signal_count += 1
            logger.debug(f"ScalpingMA SELL signal: fast={fast_ma:.4f}, slow={slow_ma:.4f}")
            return "SELL"
        
        return None


class Breakout20(BaseStrategy):
    """Breakout strategy using 20-bar high/low range."""
    
    def __init__(self, lookback: int = 20):
        super().__init__("Breakout20")
        self.lookback = lookback
    
    def generate_signal(self, bars: List) -> Optional[str]:
        """Generate signal based on 20-bar breakout."""
        if len(bars) < self.lookback + 1:
            return None
        
        # Get last closed bar (previous bar)
        last_bar = bars[-2]  # Previous bar (last closed)
        current_close = last_bar[4]
        
        # Get highs and lows for lookback period
        lookback_bars = bars[-(self.lookback + 1):-1]  # Exclude current bar
        highs = self.get_highs(lookback_bars)
        lows = self.get_lows(lookback_bars)
        
        if len(highs) < self.lookback:
            return None
        
        # Calculate 20-bar high and low
        range_high = max(highs)
        range_low = min(lows)
        
        # Check for breakout
        if current_close > range_high:
            self.last_signal = "BUY"
            self.signal_count += 1
            logger.debug(f"Breakout20 BUY signal: close={current_close:.4f} > high={range_high:.4f}")
            return "BUY"
            
        elif current_close < range_low:
            self.last_signal = "SELL"
            self.signal_count += 1
            logger.debug(f"Breakout20 SELL signal: close={current_close:.4f} < low={range_low:.4f}")
            return "SELL"
        
        return None


class RSIReversal(BaseStrategy):
    """RSI reversal strategy with cool-off period."""
    
    def __init__(self, period: int = 14, oversold: float = 30, overbought: float = 70):
        super().__init__("RSIReversal")
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
        self.last_signal_bar = -1  # Track when last signal was generated
    
    def calculate_rsi(self, closes: List[float]) -> Optional[float]:
        """Calculate RSI for given close prices."""
        if len(closes) < self.period + 1:
            return None
        
        # Calculate price changes
        deltas = np.diff(closes)
        
        # Separate gains and losses
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        # Calculate initial averages
        avg_gain = np.mean(gains[:self.period])
        avg_loss = np.mean(losses[:self.period])
        
        if avg_loss == 0:
            return 100.0
        
        # Calculate RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def generate_signal(self, bars: List) -> Optional[str]:
        """Generate signal based on RSI with cool-off period."""
        if len(bars) < self.period + 2:
            return None
        
        # Check cool-off period (no immediate opposite signals)
        current_bar_index = len(bars) - 1
        if current_bar_index - self.last_signal_bar < 2:
            return None
        
        closes = self.get_closes(bars)
        rsi = self.calculate_rsi(closes)
        
        if rsi is None:
            return None
        
        # Check for reversal signals
        if rsi < self.oversold:
            self.last_signal = "BUY"
            self.last_signal_bar = current_bar_index
            self.signal_count += 1
            logger.debug(f"RSIReversal BUY signal: RSI={rsi:.2f}")
            return "BUY"
            
        elif rsi > self.overbought:
            self.last_signal = "SELL"
            self.last_signal_bar = current_bar_index
            self.signal_count += 1
            logger.debug(f"RSIReversal SELL signal: RSI={rsi:.2f}")
            return "SELL"
        
        return None


class StrategyManager:
    """Manages all trading strategies."""
    
    def __init__(self):
        self.strategies = {
            'scalping_ma': ScalpingMA(),
            'breakout_20': Breakout20(),
            'rsi_reversal': RSIReversal()
        }
    
    def get_signals(self, symbol: str, bars: List) -> Dict[str, Optional[str]]:
        """Get signals from all strategies for given bars."""
        signals = {}
        
        for name, strategy in self.strategies.items():
            try:
                signal = strategy.generate_signal(bars)
                signals[name] = signal
            except Exception as e:
                logger.error(f"Error in strategy {name} for {symbol}: {e}")
                signals[name] = None
        
        return signals
    
    def get_strategy_stats(self) -> Dict[str, Dict]:
        """Get statistics for all strategies."""
        stats = {}
        for name, strategy in self.strategies.items():
            stats[name] = {
                'signal_count': strategy.signal_count,
                'last_signal': strategy.last_signal
            }
        return stats