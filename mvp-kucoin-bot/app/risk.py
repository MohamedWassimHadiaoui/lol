"""Risk management and position sizing for the trading bot."""

import math
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class RiskManager:
    """Manages risk, position sizing, and stop-loss/take-profit levels."""
    
    def __init__(self, config):
        self.config = config
        self.risk_per_trade = config.RISK_PER_TRADE
        self.stop_loss_pct = config.STOP_LOSS_PCT
        self.take_profit_pct = config.TAKE_PROFIT_PCT
        self.trailing_stop = config.TRAILING_STOP
        self.trailing_callback = config.TRAILING_CALLBACK
    
    def calculate_position_size(self, equity: float, entry_price: float, 
                              stop_price: float, side: str) -> int:
        """Calculate position size based on fixed fractional risk.
        
        Args:
            equity: Current account equity
            entry_price: Entry price for the trade
            stop_price: Stop loss price
            side: "BUY" or "SELL"
            
        Returns:
            Position size (number of contracts)
        """
        if equity <= 0 or entry_price <= 0:
            return 0
        
        # Calculate risk amount
        risk_amount = equity * self.risk_per_trade
        
        # Calculate price difference for stop loss
        if side == "BUY":
            price_diff = abs(entry_price - stop_price)
        else:  # SELL
            price_diff = abs(entry_price - stop_price)
        
        if price_diff <= 0:
            return 0
        
        # Calculate position size
        # For futures, we assume 1 contract = 1 unit of the underlying
        position_size = risk_amount / price_diff
        
        # Round down to ensure we don't exceed risk
        position_size = math.floor(position_size)
        
        # Ensure minimum position size of 1
        position_size = max(1, position_size)
        
        logger.debug(f"Position size calculation: equity={equity:.2f}, "
                    f"entry={entry_price:.4f}, stop={stop_price:.4f}, "
                    f"risk_amount={risk_amount:.2f}, size={position_size}")
        
        return position_size
    
    def calculate_stop_loss(self, entry_price: float, side: str) -> float:
        """Calculate stop loss price.
        
        Args:
            entry_price: Entry price
            side: "BUY" or "SELL"
            
        Returns:
            Stop loss price
        """
        if side == "BUY":
            return entry_price * (1 - self.stop_loss_pct)
        else:  # SELL
            return entry_price * (1 + self.stop_loss_pct)
    
    def calculate_take_profit(self, entry_price: float, side: str) -> float:
        """Calculate take profit price.
        
        Args:
            entry_price: Entry price
            side: "BUY" or "SELL"
            
        Returns:
            Take profit price
        """
        if side == "BUY":
            return entry_price * (1 + self.take_profit_pct)
        else:  # SELL
            return entry_price * (1 - self.take_profit_pct)
    
    def check_stop_loss(self, position: Dict, current_price: float) -> bool:
        """Check if stop loss should be triggered.
        
        Args:
            position: Position dictionary with entry_price, side, stop_loss
            current_price: Current market price
            
        Returns:
            True if stop loss should be triggered
        """
        if not position or 'stop_loss' not in position:
            return False
        
        side = position['side']
        stop_loss = position['stop_loss']
        
        if side == "BUY" and current_price <= stop_loss:
            return True
        elif side == "SELL" and current_price >= stop_loss:
            return True
        
        return False
    
    def check_take_profit(self, position: Dict, current_price: float) -> bool:
        """Check if take profit should be triggered.
        
        Args:
            position: Position dictionary with entry_price, side, take_profit
            current_price: Current market price
            
        Returns:
            True if take profit should be triggered
        """
        if not position or 'take_profit' not in position:
            return False
        
        side = position['side']
        take_profit = position['take_profit']
        
        if side == "BUY" and current_price >= take_profit:
            return True
        elif side == "SELL" and current_price <= take_profit:
            return True
        
        return False
    
    def update_trailing_stop(self, position: Dict, current_price: float) -> Optional[float]:
        """Update trailing stop loss if enabled.
        
        Args:
            position: Position dictionary
            current_price: Current market price
            
        Returns:
            New trailing stop price or None if no update
        """
        if not self.trailing_stop or not position:
            return None
        
        side = position['side']
        entry_price = position['entry_price']
        current_stop = position.get('stop_loss', 0)
        
        if side == "BUY":
            # For long positions, trail stop up
            if current_price > entry_price:
                new_stop = current_price * (1 - self.trailing_callback)
                if new_stop > current_stop:
                    logger.debug(f"Trailing stop updated: {current_stop:.4f} -> {new_stop:.4f}")
                    return new_stop
        else:  # SELL
            # For short positions, trail stop down
            if current_price < entry_price:
                new_stop = current_price * (1 + self.trailing_callback)
                if new_stop < current_stop or current_stop == 0:
                    logger.debug(f"Trailing stop updated: {current_stop:.4f} -> {new_stop:.4f}")
                    return new_stop
        
        return None
    
    def calculate_pnl(self, position: Dict, current_price: float) -> float:
        """Calculate unrealized PnL for a position.
        
        Args:
            position: Position dictionary
            current_price: Current market price
            
        Returns:
            Unrealized PnL
        """
        if not position:
            return 0.0
        
        entry_price = position['entry_price']
        size = position['size']
        side = position['side']
        
        if side == "BUY":
            return (current_price - entry_price) * size
        else:  # SELL
            return (entry_price - current_price) * size
    
    def calculate_realized_pnl(self, entry_price: float, exit_price: float, 
                             size: int, side: str) -> float:
        """Calculate realized PnL for a closed position.
        
        Args:
            entry_price: Entry price
            exit_price: Exit price
            size: Position size
            side: "BUY" or "SELL"
            
        Returns:
            Realized PnL
        """
        if side == "BUY":
            return (exit_price - entry_price) * size
        else:  # SELL
            return (entry_price - exit_price) * size
    
    def validate_position(self, position: Dict) -> bool:
        """Validate position data integrity.
        
        Args:
            position: Position dictionary
            
        Returns:
            True if position is valid
        """
        required_fields = ['symbol', 'side', 'size', 'entry_price', 'stop_loss', 'take_profit']
        
        if not position:
            return False
        
        for field in required_fields:
            if field not in position:
                logger.warning(f"Position missing required field: {field}")
                return False
        
        if position['side'] not in ['BUY', 'SELL']:
            logger.warning(f"Invalid position side: {position['side']}")
            return False
        
        if position['size'] <= 0:
            logger.warning(f"Invalid position size: {position['size']}")
            return False
        
        return True