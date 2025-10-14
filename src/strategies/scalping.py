"""
Scalping Strategy
Quick trades to capture small price movements
"""

import pandas as pd
from typing import Dict, Any
from .base_strategy import BaseStrategy


class ScalpingStrategy(BaseStrategy):
    """Scalping strategy for quick profits"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize scalping strategy
        
        Args:
            config: Strategy configuration
        """
        super().__init__("Scalping", config)
        self.quick_profit_target = config.get('quick_profit_target', 0.003)  # 0.3%
        self.max_hold_time = config.get('max_hold_time', 300)  # 5 minutes
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze market for scalping opportunities
        
        Args:
            data: OHLCV DataFrame with indicators
            
        Returns:
            Trading signal
        """
        if len(data) < 20:
            return self._no_signal()
        
        current = data.iloc[-1]
        prev = data.iloc[-2]
        
        # Get indicators
        rsi = current.get('rsi', 50)
        macd_histogram = current.get('macd_histogram', 0)
        bb_upper = current.get('bb_upper', 0)
        bb_lower = current.get('bb_lower', 0)
        ema_9 = current.get('ema_9', current['close'])
        
        # Check for quick scalp opportunities
        signal = self._no_signal()
        
        # Buy signal: Price near lower Bollinger Band, RSI oversold, MACD turning positive
        if (current['close'] < bb_lower * 1.001 and 
            rsi < 40 and 
            macd_histogram > prev.get('macd_histogram', 0) and
            current['close'] > ema_9 * 0.998):
            
            entry_price = current['close']
            stop_loss = entry_price * 0.995  # 0.5% stop loss
            take_profit = entry_price * (1 + self.quick_profit_target)
            
            signal = {
                'action': 'buy',
                'confidence': 0.7,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': 'Scalping buy: Price at support, RSI oversold, bullish momentum'
            }
        
        # Sell signal: Price near upper Bollinger Band, RSI overbought, MACD turning negative
        elif (current['close'] > bb_upper * 0.999 and 
              rsi > 60 and 
              macd_histogram < prev.get('macd_histogram', 0) and
              current['close'] < ema_9 * 1.002):
            
            entry_price = current['close']
            stop_loss = entry_price * 1.005  # 0.5% stop loss
            take_profit = entry_price * (1 - self.quick_profit_target)
            
            signal = {
                'action': 'sell',
                'confidence': 0.7,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': 'Scalping sell: Price at resistance, RSI overbought, bearish momentum'
            }
        
        return signal
    
    def get_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float
    ) -> int:
        """
        Calculate position size for scalping
        
        Args:
            account_balance: Account balance
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Position size
        """
        # Use 1% risk per trade for scalping
        risk_amount = account_balance * 0.01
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
            'reason': 'No scalping opportunity'
        }
