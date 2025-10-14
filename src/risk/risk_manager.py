"""
Risk Manager
Manages position sizing, stop-loss, take-profit, and overall risk
"""

import numpy as np
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from ..utils.logger import get_logger


class RiskManager:
    """Manages trading risk and position sizing"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize risk manager
        
        Args:
            config: Risk management configuration
        """
        self.config = config
        self.logger = get_logger()
        
        # Risk parameters
        self.risk_per_trade = config.get('risk_per_trade', 0.02)  # 2%
        self.max_leverage = config.get('max_leverage', 5)
        self.stop_loss_pct = config.get('stop_loss_pct', 0.01)  # 1%
        self.take_profit_pct = config.get('take_profit_pct', 0.02)  # 2%
        self.trailing_stop_pct = config.get('trailing_stop_pct', 0.005)  # 0.5%
        self.max_daily_loss = config.get('max_daily_loss', 0.05)  # 5%
        
        # Tracking
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.last_reset_date = datetime.now().date()
        self.trailing_stops: Dict[str, float] = {}  # order_id -> trailing_stop_price
        
        self.logger.info("Risk Manager initialized")
    
    def calculate_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss_price: float,
        leverage: int = 1
    ) -> int:
        """
        Calculate position size based on risk parameters
        
        Args:
            account_balance: Total account balance
            entry_price: Entry price
            stop_loss_price: Stop loss price
            leverage: Leverage to use
            
        Returns:
            Position size (number of contracts)
        """
        # Amount to risk on this trade
        risk_amount = account_balance * self.risk_per_trade
        
        # Price difference (risk per contract)
        price_diff = abs(entry_price - stop_loss_price)
        
        if price_diff == 0:
            self.logger.warning("Stop loss price equals entry price")
            return 0
        
        # Calculate base position size
        position_size = risk_amount / price_diff
        
        # Apply leverage (carefully)
        leverage = min(leverage, self.max_leverage)
        position_size = int(position_size * leverage)
        
        # Ensure minimum position size
        position_size = max(1, position_size)
        
        # Log calculation
        self.logger.info(
            f"Position size calculated: {position_size} contracts "
            f"(Risk: ${risk_amount:.2f}, Leverage: {leverage}x)"
        )
        
        return position_size
    
    def calculate_stop_loss(
        self,
        entry_price: float,
        side: str,
        custom_pct: Optional[float] = None
    ) -> float:
        """
        Calculate stop loss price
        
        Args:
            entry_price: Entry price
            side: 'buy' or 'sell'
            custom_pct: Custom stop loss percentage
            
        Returns:
            Stop loss price
        """
        stop_pct = custom_pct if custom_pct else self.stop_loss_pct
        
        if side == 'buy':
            stop_loss = entry_price * (1 - stop_pct)
        else:  # sell
            stop_loss = entry_price * (1 + stop_pct)
        
        return stop_loss
    
    def calculate_take_profit(
        self,
        entry_price: float,
        side: str,
        custom_pct: Optional[float] = None
    ) -> float:
        """
        Calculate take profit price
        
        Args:
            entry_price: Entry price
            side: 'buy' or 'sell'
            custom_pct: Custom take profit percentage
            
        Returns:
            Take profit price
        """
        tp_pct = custom_pct if custom_pct else self.take_profit_pct
        
        if side == 'buy':
            take_profit = entry_price * (1 + tp_pct)
        else:  # sell
            take_profit = entry_price * (1 - tp_pct)
        
        return take_profit
    
    def update_trailing_stop(
        self,
        order_id: str,
        entry_price: float,
        current_price: float,
        side: str
    ) -> Optional[float]:
        """
        Update trailing stop for a position
        
        Args:
            order_id: Order ID
            entry_price: Entry price
            current_price: Current market price
            side: 'buy' or 'sell'
            
        Returns:
            New trailing stop price or None
        """
        # Initialize trailing stop if not exists
        if order_id not in self.trailing_stops:
            self.trailing_stops[order_id] = self.calculate_stop_loss(entry_price, side)
        
        current_stop = self.trailing_stops[order_id]
        
        if side == 'buy':
            # For long positions, move stop up as price rises
            new_stop = current_price * (1 - self.trailing_stop_pct)
            if new_stop > current_stop:
                self.trailing_stops[order_id] = new_stop
                self.logger.info(f"Trailing stop updated for {order_id}: {new_stop:.2f}")
                return new_stop
        else:  # sell
            # For short positions, move stop down as price falls
            new_stop = current_price * (1 + self.trailing_stop_pct)
            if new_stop < current_stop:
                self.trailing_stops[order_id] = new_stop
                self.logger.info(f"Trailing stop updated for {order_id}: {new_stop:.2f}")
                return new_stop
        
        return None
    
    def check_stop_triggered(
        self,
        order_id: str,
        current_price: float,
        side: str
    ) -> bool:
        """
        Check if trailing stop has been triggered
        
        Args:
            order_id: Order ID
            current_price: Current market price
            side: 'buy' or 'sell'
            
        Returns:
            True if stop triggered
        """
        if order_id not in self.trailing_stops:
            return False
        
        stop_price = self.trailing_stops[order_id]
        
        if side == 'buy' and current_price <= stop_price:
            self.logger.warning(f"Stop loss triggered for {order_id} at {current_price:.2f}")
            return True
        elif side == 'sell' and current_price >= stop_price:
            self.logger.warning(f"Stop loss triggered for {order_id} at {current_price:.2f}")
            return True
        
        return False
    
    def can_trade(self, account_balance: float) -> bool:
        """
        Check if trading is allowed based on daily loss limits
        
        Args:
            account_balance: Current account balance
            
        Returns:
            True if trading allowed
        """
        # Reset daily tracking if new day
        current_date = datetime.now().date()
        if current_date != self.last_reset_date:
            self.daily_pnl = 0.0
            self.daily_trades = 0
            self.last_reset_date = current_date
            self.logger.info("Daily risk metrics reset")
        
        # Check daily loss limit
        max_loss = account_balance * self.max_daily_loss
        
        if self.daily_pnl < -max_loss:
            self.logger.warning(
                f"Daily loss limit reached: ${abs(self.daily_pnl):.2f} / ${max_loss:.2f}"
            )
            return False
        
        return True
    
    def record_trade(self, pnl: float) -> None:
        """
        Record trade result for daily tracking
        
        Args:
            pnl: Profit/loss from trade
        """
        self.daily_pnl += pnl
        self.daily_trades += 1
        
        self.logger.info(
            f"Trade recorded: PnL ${pnl:.2f} | Daily PnL: ${self.daily_pnl:.2f} | "
            f"Trades today: {self.daily_trades}"
        )
    
    def validate_trade(
        self,
        account_balance: float,
        position_size: int,
        entry_price: float,
        leverage: int
    ) -> tuple[bool, str]:
        """
        Validate if a trade meets risk requirements
        
        Args:
            account_balance: Account balance
            position_size: Position size
            entry_price: Entry price
            leverage: Leverage
            
        Returns:
            Tuple of (is_valid, reason)
        """
        # Check if trading is allowed
        if not self.can_trade(account_balance):
            return False, "Daily loss limit reached"
        
        # Check leverage
        if leverage > self.max_leverage:
            return False, f"Leverage {leverage}x exceeds maximum {self.max_leverage}x"
        
        # Check position size
        position_value = position_size * entry_price
        max_position_value = account_balance * leverage
        
        if position_value > max_position_value:
            return False, f"Position value ${position_value:.2f} exceeds limit ${max_position_value:.2f}"
        
        # Check if position size is reasonable
        if position_size <= 0:
            return False, "Invalid position size"
        
        return True, "Trade validated"
    
    def get_optimal_leverage(
        self,
        account_balance: float,
        position_size: int,
        entry_price: float
    ) -> int:
        """
        Calculate optimal leverage for a position
        
        Args:
            account_balance: Account balance
            position_size: Desired position size
            entry_price: Entry price
            
        Returns:
            Optimal leverage (1 to max_leverage)
        """
        position_value = position_size * entry_price
        required_leverage = position_value / account_balance
        
        # Round up and cap at max leverage
        optimal_leverage = min(int(np.ceil(required_leverage)), self.max_leverage)
        
        # Ensure at least 1x leverage
        optimal_leverage = max(1, optimal_leverage)
        
        return optimal_leverage
    
    def calculate_risk_reward_ratio(
        self,
        entry_price: float,
        stop_loss: float,
        take_profit: float
    ) -> float:
        """
        Calculate risk-reward ratio
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            
        Returns:
            Risk-reward ratio
        """
        risk = abs(entry_price - stop_loss)
        reward = abs(take_profit - entry_price)
        
        if risk == 0:
            return 0.0
        
        return reward / risk
    
    def should_take_trade(
        self,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        confidence: float,
        min_risk_reward: float = 1.5
    ) -> tuple[bool, str]:
        """
        Determine if a trade should be taken based on risk-reward
        
        Args:
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            confidence: Signal confidence (0-1)
            min_risk_reward: Minimum acceptable risk-reward ratio
            
        Returns:
            Tuple of (should_take, reason)
        """
        rr_ratio = self.calculate_risk_reward_ratio(entry_price, stop_loss, take_profit)
        
        # Adjust minimum RR based on confidence
        adjusted_min_rr = min_risk_reward * (2 - confidence)  # Lower RR needed for high confidence
        
        if rr_ratio < adjusted_min_rr:
            return False, f"Risk-reward ratio {rr_ratio:.2f} below minimum {adjusted_min_rr:.2f}"
        
        return True, f"Risk-reward ratio {rr_ratio:.2f} acceptable"
    
    def remove_trailing_stop(self, order_id: str) -> None:
        """
        Remove trailing stop tracking for closed position
        
        Args:
            order_id: Order ID
        """
        if order_id in self.trailing_stops:
            del self.trailing_stops[order_id]
    
    def get_daily_stats(self) -> Dict[str, Any]:
        """
        Get daily risk statistics
        
        Returns:
            Dictionary of daily stats
        """
        return {
            'daily_pnl': self.daily_pnl,
            'daily_trades': self.daily_trades,
            'max_daily_loss': self.max_daily_loss,
            'trading_allowed': self.can_trade(1000000)  # Dummy balance for check
        }
