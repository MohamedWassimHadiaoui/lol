"""
Risk management for the KuCoin Futures Trading Bot
"""
import math
from typing import Tuple, Optional, Dict
from . import config

class RiskManager:
    """Handles position sizing, stop loss, and take profit calculations"""
    
    def __init__(self):
        self.risk_per_trade = config.RISK_PER_TRADE
        self.stop_loss_pct = config.STOP_LOSS_PCT
        self.take_profit_pct = config.TAKE_PROFIT_PCT
        self.trailing_stop = config.TRAILING_STOP
        self.trailing_callback = config.TRAILING_CALLBACK
    
    def calculate_position_size(self, equity: float, entry_price: float, stop_price: float) -> int:
        """
        Calculate position size based on fixed fractional risk
        
        Args:
            equity: Account equity
            entry_price: Entry price
            stop_price: Stop loss price
            
        Returns:
            Position size (minimum 1)
        """
        if equity <= 0 or entry_price <= 0 or stop_price <= 0:
            return 1
        
        risk_amount = equity * self.risk_per_trade
        price_diff = abs(entry_price - stop_price)
        
        if price_diff == 0:
            return 1
        
        # Size = Risk Amount / Price Difference
        size = risk_amount / price_diff
        
        # Ensure minimum size of 1
        return max(1, int(size))
    
    def calculate_stop_take_prices(self, entry_price: float, side: str) -> Tuple[float, float]:
        """
        Calculate stop loss and take profit prices
        
        Args:
            entry_price: Entry price
            side: "BUY" or "SELL"
            
        Returns:
            (stop_loss_price, take_profit_price)
        """
        if side == "BUY":
            stop_loss = entry_price * (1 - self.stop_loss_pct)
            take_profit = entry_price * (1 + self.take_profit_pct)
        else:  # SELL
            stop_loss = entry_price * (1 + self.stop_loss_pct)
            take_profit = entry_price * (1 - self.take_profit_pct)
        
        return stop_loss, take_profit
    
    def check_stop_take_hit(self, position: Dict, current_price: float) -> Optional[str]:
        """
        Check if stop loss or take profit is hit
        
        Args:
            position: Position dictionary with entry, stop_loss, take_profit, side
            current_price: Current market price
            
        Returns:
            "STOP" if stop loss hit, "TAKE" if take profit hit, None otherwise
        """
        if not position or current_price <= 0:
            return None
        
        side = position.get('side')
        stop_loss = position.get('stop_loss')
        take_profit = position.get('take_profit')
        
        if not all([side, stop_loss, take_profit]):
            return None
        
        if side == "BUY":
            # Long position
            if current_price <= stop_loss:
                return "STOP"
            elif current_price >= take_profit:
                return "TAKE"
        else:  # SELL
            # Short position
            if current_price >= stop_loss:
                return "STOP"
            elif current_price <= take_profit:
                return "TAKE"
        
        return None
    
    def update_trailing_stop(self, position: Dict, current_price: float) -> Optional[float]:
        """
        Update trailing stop loss
        
        Args:
            position: Position dictionary
            current_price: Current market price
            
        Returns:
            New stop loss price if updated, None otherwise
        """
        if not self.trailing_stop or not position:
            return None
        
        side = position.get('side')
        entry_price = position.get('entry_price')
        current_stop = position.get('stop_loss')
        
        if not all([side, entry_price, current_stop]):
            return None
        
        if side == "BUY":
            # Long position - trail stop up
            # Only update if price moved favorably
            if current_price > entry_price:
                new_stop = current_price * (1 - self.trailing_callback)
                if new_stop > current_stop:
                    return new_stop
        else:  # SELL
            # Short position - trail stop down
            # Only update if price moved favorably
            if current_price < entry_price:
                new_stop = current_price * (1 + self.trailing_callback)
                if new_stop < current_stop:
                    return new_stop
        
        return None
    
    def calculate_pnl(self, position: Dict, current_price: float) -> float:
        """
        Calculate unrealized PnL for a position
        
        Args:
            position: Position dictionary
            current_price: Current market price
            
        Returns:
            Unrealized PnL
        """
        if not position or current_price <= 0:
            return 0.0
        
        side = position.get('side')
        entry_price = position.get('entry_price')
        size = position.get('size', 0)
        
        if not all([side, entry_price]) or size == 0:
            return 0.0
        
        if side == "BUY":
            # Long position
            pnl = (current_price - entry_price) * size
        else:  # SELL
            # Short position
            pnl = (entry_price - current_price) * size
        
        return pnl
    
    def calculate_realized_pnl(self, entry_price: float, exit_price: float, size: int, side: str) -> float:
        """
        Calculate realized PnL for a closed position
        
        Args:
            entry_price: Entry price
            exit_price: Exit price
            size: Position size
            side: "BUY" or "SELL"
            
        Returns:
            Realized PnL
        """
        if size == 0 or entry_price <= 0 or exit_price <= 0:
            return 0.0
        
        if side == "BUY":
            # Long position
            pnl = (exit_price - entry_price) * size
        else:  # SELL
            # Short position
            pnl = (entry_price - exit_price) * size
        
        return pnl
    
    def validate_trade(self, equity: float, position_size: int, entry_price: float) -> bool:
        """
        Validate if a trade is acceptable based on risk parameters
        
        Args:
            equity: Account equity
            position_size: Proposed position size
            entry_price: Entry price
            
        Returns:
            True if trade is acceptable, False otherwise
        """
        if equity <= 0 or position_size <= 0 or entry_price <= 0:
            return False
        
        # Check if trade size is reasonable relative to equity
        trade_value = position_size * entry_price
        max_trade_value = equity * 0.5  # Max 50% of equity per trade
        
        if trade_value > max_trade_value:
            print(f"Trade rejected: Trade value {trade_value:.2f} exceeds max {max_trade_value:.2f}")
            return False
        
        return True

# Global instance
risk_manager = RiskManager()