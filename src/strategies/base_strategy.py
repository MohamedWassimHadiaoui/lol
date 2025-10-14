"""
Base strategy class for all trading strategies
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional, Tuple
import pandas as pd
from enum import Enum
from loguru import logger


class SignalType(Enum):
    """Trading signal types"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class TradingSignal:
    """Trading signal with confidence and metadata"""
    
    def __init__(self, signal_type: SignalType, confidence: float, 
                 entry_price: float = None, stop_loss: float = None, 
                 take_profit: float = None, metadata: Dict = None):
        self.signal_type = signal_type
        self.confidence = max(0.0, min(1.0, confidence))  # Clamp between 0 and 1
        self.entry_price = entry_price
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.metadata = metadata or {}
        self.timestamp = pd.Timestamp.now()
    
    def __repr__(self):
        return f"TradingSignal({self.signal_type.value}, confidence={self.confidence:.2f})"


class BaseStrategy(ABC):
    """Base class for all trading strategies"""
    
    def __init__(self, name: str):
        self.name = name
        self.is_active = True
        self.parameters = {}
        self.last_signal = None
        self.performance_metrics = {
            'total_signals': 0,
            'profitable_signals': 0,
            'win_rate': 0.0,
            'avg_return': 0.0
        }
    
    @abstractmethod
    def generate_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """
        Generate trading signal based on market data and indicators
        
        Args:
            data: OHLCV market data
            indicators: Technical indicators
            
        Returns:
            TradingSignal object
        """
        pass
    
    @abstractmethod
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """
        Calculate position size for the given signal
        
        Args:
            signal: Trading signal
            balance: Available balance
            current_price: Current market price
            risk_per_trade: Risk per trade as percentage of balance
            
        Returns:
            Position size
        """
        pass
    
    def validate_signal(self, signal: TradingSignal, data: pd.DataFrame) -> bool:
        """
        Validate if the signal is actionable
        
        Args:
            signal: Trading signal to validate
            data: Market data
            
        Returns:
            True if signal is valid
        """
        try:
            # Basic validation
            if signal.confidence < 0.3:  # Minimum confidence threshold
                return False
            
            # Check if we have enough data
            if len(data) < 20:
                return False
            
            # Check for recent opposite signals to avoid whipsaws
            if (self.last_signal and 
                self.last_signal.signal_type != SignalType.HOLD and
                signal.signal_type != SignalType.HOLD and
                self.last_signal.signal_type != signal.signal_type):
                
                time_diff = signal.timestamp - self.last_signal.timestamp
                if time_diff.total_seconds() < 300:  # 5 minutes minimum between opposite signals
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating signal: {e}")
            return False
    
    def update_performance(self, signal_return: float):
        """Update strategy performance metrics"""
        try:
            self.performance_metrics['total_signals'] += 1
            
            if signal_return > 0:
                self.performance_metrics['profitable_signals'] += 1
            
            # Update win rate
            total = self.performance_metrics['total_signals']
            profitable = self.performance_metrics['profitable_signals']
            self.performance_metrics['win_rate'] = profitable / total if total > 0 else 0
            
            # Update average return (simple moving average)
            current_avg = self.performance_metrics['avg_return']
            self.performance_metrics['avg_return'] = (current_avg * (total - 1) + signal_return) / total
            
        except Exception as e:
            logger.error(f"Error updating performance: {e}")
    
    def get_strategy_info(self) -> Dict:
        """Get strategy information and performance"""
        return {
            'name': self.name,
            'is_active': self.is_active,
            'parameters': self.parameters,
            'performance': self.performance_metrics,
            'last_signal': {
                'type': self.last_signal.signal_type.value if self.last_signal else None,
                'confidence': self.last_signal.confidence if self.last_signal else None,
                'timestamp': self.last_signal.timestamp if self.last_signal else None
            }
        }
    
    def set_parameters(self, **kwargs):
        """Set strategy parameters"""
        self.parameters.update(kwargs)
        logger.info(f"Updated {self.name} parameters: {kwargs}")
    
    def activate(self):
        """Activate the strategy"""
        self.is_active = True
        logger.info(f"Strategy {self.name} activated")
    
    def deactivate(self):
        """Deactivate the strategy"""
        self.is_active = False
        logger.info(f"Strategy {self.name} deactivated")