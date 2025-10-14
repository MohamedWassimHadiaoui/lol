"""
Momentum Reversal Strategy
Trade based on price overextension expecting reversal
"""

import pandas as pd
from typing import Dict, Any
from .base_strategy import BaseStrategy


class MomentumReversalStrategy(BaseStrategy):
    """Momentum reversal trading strategy"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize momentum reversal strategy
        
        Args:
            config: Strategy configuration
        """
        super().__init__("Momentum Reversal", config)
        self.rsi_overbought = config.get('rsi_overbought', 70)
        self.rsi_oversold = config.get('rsi_oversold', 30)
        self.macd_threshold = config.get('macd_threshold', 0)
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze market for momentum reversal opportunities
        
        Args:
            data: OHLCV DataFrame with indicators
            
        Returns:
            Trading signal
        """
        if len(data) < 30:
            return self._no_signal()
        
        current = data.iloc[-1]
        prev = data.iloc[-2]
        prev2 = data.iloc[-3]
        
        # Get indicators
        rsi = current.get('rsi', 50)
        rsi_prev = prev.get('rsi', 50)
        macd = current.get('macd', 0)
        macd_signal = current.get('macd_signal', 0)
        macd_prev = prev.get('macd', 0)
        bb_upper = current.get('bb_upper', 0)
        bb_lower = current.get('bb_lower', 0)
        
        signal = self._no_signal()
        
        # Bullish reversal: RSI was oversold and turning up, MACD crossing above signal
        if (rsi_prev < self.rsi_oversold and 
            rsi > rsi_prev and  # RSI turning up
            macd > macd_signal and 
            macd_prev <= prev.get('macd_signal', 0) and  # MACD bullish crossover
            current['close'] < bb_lower * 1.01):  # Price near lower BB
            
            entry_price = current['close']
            stop_loss = data.iloc[-self.rsi_oversold:]['low'].min() * 0.998
            take_profit = entry_price + (entry_price - stop_loss) * 2.5
            
            confidence = 0.75 + (self.rsi_oversold - rsi_prev) / 100  # Higher confidence if more oversold
            
            signal = {
                'action': 'buy',
                'confidence': min(confidence, 0.9),
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': f'Bullish reversal: RSI from {rsi_prev:.1f} to {rsi:.1f}, MACD crossover'
            }
        
        # Bearish reversal: RSI was overbought and turning down, MACD crossing below signal
        elif (rsi_prev > self.rsi_overbought and 
              rsi < rsi_prev and  # RSI turning down
              macd < macd_signal and 
              macd_prev >= prev.get('macd_signal', 0) and  # MACD bearish crossover
              current['close'] > bb_upper * 0.99):  # Price near upper BB
            
            entry_price = current['close']
            stop_loss = data.iloc[-self.rsi_overbought:]['high'].max() * 1.002
            take_profit = entry_price - (stop_loss - entry_price) * 2.5
            
            confidence = 0.75 + (rsi_prev - self.rsi_overbought) / 100  # Higher confidence if more overbought
            
            signal = {
                'action': 'sell',
                'confidence': min(confidence, 0.9),
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': f'Bearish reversal: RSI from {rsi_prev:.1f} to {rsi:.1f}, MACD crossover'
            }
        
        return signal
    
    def get_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float
    ) -> int:
        """
        Calculate position size for momentum reversal
        
        Args:
            account_balance: Account balance
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Position size
        """
        # Use 1.5% risk per trade
        risk_amount = account_balance * 0.015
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
            'reason': 'No momentum reversal detected'
        }
