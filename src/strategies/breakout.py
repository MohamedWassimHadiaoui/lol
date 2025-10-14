"""
Breakout Strategy
Trade when price breaks through support or resistance levels
"""

import pandas as pd
import numpy as np
from typing import Dict, Any
from .base_strategy import BaseStrategy
from ..analysis.technical_indicators import TechnicalIndicators


class BreakoutStrategy(BaseStrategy):
    """Breakout trading strategy"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize breakout strategy
        
        Args:
            config: Strategy configuration
        """
        super().__init__("Breakout", config)
        self.lookback_period = config.get('lookback_period', 20)
        self.volume_threshold = config.get('volume_threshold', 1.5)
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze market for breakout opportunities
        
        Args:
            data: OHLCV DataFrame with indicators
            
        Returns:
            Trading signal
        """
        if len(data) < self.lookback_period + 10:
            return self._no_signal()
        
        current = data.iloc[-1]
        recent = data.iloc[-self.lookback_period:]
        
        # Calculate support and resistance
        resistance = recent['high'].max()
        support = recent['low'].min()
        
        # Calculate average volume
        avg_volume = recent['volume'].mean()
        
        # Get ATR for stop loss
        atr = current.get('atr', 0)
        
        signal = self._no_signal()
        
        # Bullish breakout: Price breaks above resistance with high volume
        if (current['close'] > resistance and 
            current['volume'] > avg_volume * self.volume_threshold and
            current['close'] > current['open']):  # Bullish candle
            
            entry_price = current['close']
            stop_loss = resistance * 0.998  # Stop just below breakout level
            take_profit = entry_price + (entry_price - stop_loss) * 2  # 2:1 reward:risk
            
            signal = {
                'action': 'buy',
                'confidence': 0.8,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': f'Bullish breakout above {resistance:.2f} with high volume'
            }
        
        # Bearish breakdown: Price breaks below support with high volume
        elif (current['close'] < support and 
              current['volume'] > avg_volume * self.volume_threshold and
              current['close'] < current['open']):  # Bearish candle
            
            entry_price = current['close']
            stop_loss = support * 1.002  # Stop just above breakdown level
            take_profit = entry_price - (stop_loss - entry_price) * 2  # 2:1 reward:risk
            
            signal = {
                'action': 'sell',
                'confidence': 0.8,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': f'Bearish breakdown below {support:.2f} with high volume'
            }
        
        return signal
    
    def get_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float
    ) -> int:
        """
        Calculate position size for breakout
        
        Args:
            account_balance: Account balance
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Position size
        """
        # Use 2% risk per trade for breakouts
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
            'reason': 'No breakout detected'
        }
