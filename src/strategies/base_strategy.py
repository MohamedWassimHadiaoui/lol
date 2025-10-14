"""
Base Strategy
Abstract base class for all trading strategies
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import pandas as pd


class BaseStrategy(ABC):
    """Abstract base class for trading strategies"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        """
        Initialize strategy
        
        Args:
            name: Strategy name
            config: Strategy configuration
        """
        self.name = name
        self.config = config
    
    @abstractmethod
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze market data and generate trading signals
        
        Args:
            data: OHLCV DataFrame with technical indicators
            
        Returns:
            Dictionary with signal information:
            {
                'action': 'buy', 'sell', or 'hold',
                'confidence': 0.0 to 1.0,
                'entry_price': float,
                'stop_loss': float,
                'take_profit': float,
                'reason': str
            }
        """
        pass
    
    @abstractmethod
    def get_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float
    ) -> int:
        """
        Calculate position size
        
        Args:
            account_balance: Account balance
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Position size (number of contracts)
        """
        pass
    
    def validate_signal(self, signal: Dict[str, Any]) -> bool:
        """
        Validate trading signal
        
        Args:
            signal: Trading signal dictionary
            
        Returns:
            True if signal is valid
        """
        required_keys = ['action', 'confidence', 'entry_price', 'stop_loss', 'take_profit']
        
        if not all(key in signal for key in required_keys):
            return False
        
        if signal['action'] not in ['buy', 'sell', 'hold']:
            return False
        
        if not (0.0 <= signal['confidence'] <= 1.0):
            return False
        
        return True
