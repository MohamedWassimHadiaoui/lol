"""
Fibonacci Retracement Strategy
Trade based on Fibonacci retracement levels
"""

import pandas as pd
import numpy as np
from typing import Dict, Any
from .base_strategy import BaseStrategy
from ..analysis.technical_indicators import TechnicalIndicators


class FibonacciRetracementStrategy(BaseStrategy):
    """Fibonacci retracement trading strategy"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Fibonacci retracement strategy
        
        Args:
            config: Strategy configuration
        """
        super().__init__("Fibonacci Retracement", config)
        self.lookback_bars = config.get('lookback_bars', 100)
        self.key_levels = config.get('key_levels', [0.236, 0.382, 0.5, 0.618, 0.786])
        self.tolerance = 0.002  # 0.2% tolerance for level touch
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze market for Fibonacci retracement opportunities
        
        Args:
            data: OHLCV DataFrame with indicators
            
        Returns:
            Trading signal
        """
        if len(data) < self.lookback_bars:
            return self._no_signal()
        
        recent_data = data.iloc[-self.lookback_bars:]
        current = data.iloc[-1]
        
        # Find swing high and low
        swing_high = recent_data['high'].max()
        swing_low = recent_data['low'].min()
        
        # Determine trend direction
        trend = TechnicalIndicators.detect_trend(data['close'], period=50)
        
        # Calculate Fibonacci levels
        fib_levels = TechnicalIndicators.calculate_fibonacci_levels(
            swing_high, swing_low, self.key_levels
        )
        
        signal = self._no_signal()
        current_price = current['close']
        
        # Check if price is near any Fibonacci level
        for level_name, level_price in fib_levels.items():
            if level_name in ['high', 'low']:
                continue
            
            # Check if price is within tolerance of this level
            if abs(current_price - level_price) / current_price <= self.tolerance:
                
                # Bullish setup: Uptrend, price retracing to support level
                if trend == 'uptrend' and current_price < swing_high * 0.95:
                    
                    # Confirm with RSI and MACD
                    rsi = current.get('rsi', 50)
                    macd_histogram = current.get('macd_histogram', 0)
                    
                    if rsi < 55 and macd_histogram > -0.1:  # Not overbought, momentum not too negative
                        entry_price = current_price
                        stop_loss = level_price * 0.995  # Stop below Fibonacci level
                        take_profit = swing_high * 1.01  # Target previous high
                        
                        confidence = 0.7 + (0.618 - float(level_name.split('_')[1])) * 0.3  # Higher confidence at 0.618
                        
                        signal = {
                            'action': 'buy',
                            'confidence': min(confidence, 0.9),
                            'entry_price': entry_price,
                            'stop_loss': stop_loss,
                            'take_profit': take_profit,
                            'reason': f'Fibonacci buy at {level_name} level ({level_price:.2f}) in uptrend'
                        }
                        break
                
                # Bearish setup: Downtrend, price retracing to resistance level
                elif trend == 'downtrend' and current_price > swing_low * 1.05:
                    
                    # Confirm with RSI and MACD
                    rsi = current.get('rsi', 50)
                    macd_histogram = current.get('macd_histogram', 0)
                    
                    if rsi > 45 and macd_histogram < 0.1:  # Not oversold, momentum not too positive
                        entry_price = current_price
                        stop_loss = level_price * 1.005  # Stop above Fibonacci level
                        take_profit = swing_low * 0.99  # Target previous low
                        
                        confidence = 0.7 + (0.618 - float(level_name.split('_')[1])) * 0.3
                        
                        signal = {
                            'action': 'sell',
                            'confidence': min(confidence, 0.9),
                            'entry_price': entry_price,
                            'stop_loss': stop_loss,
                            'take_profit': take_profit,
                            'reason': f'Fibonacci sell at {level_name} level ({level_price:.2f}) in downtrend'
                        }
                        break
        
        return signal
    
    def get_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float
    ) -> int:
        """
        Calculate position size for Fibonacci strategy
        
        Args:
            account_balance: Account balance
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Position size
        """
        # Use 2% risk per trade
        risk_amount = account_balance * 0.02
        price_diff = abs(entry_price - stop_loss)
        
        if price_diff == 0:
            return 0
        
        position_size = int(risk_amount / price_diff)
        return max(1, position_size)
    
    def _no_signal(self) -> Dict[str, Any]:
        """Return no signal"""
        return {
            'action': 'hold',
            'confidence': 0.0,
            'entry_price': 0,
            'stop_loss': 0,
            'take_profit': 0,
            'reason': 'No Fibonacci level opportunity'
        }
