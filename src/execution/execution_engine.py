"""
Execution Engine
Manages trade execution, position tracking, and order management
"""

import time
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

from ..api.kucoin_client import KuCoinFuturesClient
from ..risk.risk_manager import RiskManager
from ..utils.logger import get_logger


class PositionSide(Enum):
    """Position side enum"""
    LONG = "buy"
    SHORT = "sell"
    NONE = "none"


class OrderStatus(Enum):
    """Order status enum"""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Position:
    """Represents a trading position"""
    
    def __init__(
        self,
        order_id: str,
        symbol: str,
        side: str,
        size: int,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        leverage: int
    ):
        """
        Initialize position
        
        Args:
            order_id: Order ID
            symbol: Trading symbol
            side: 'buy' or 'sell'
            size: Position size
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            leverage: Leverage used
        """
        self.order_id = order_id
        self.symbol = symbol
        self.side = side
        self.size = size
        self.entry_price = entry_price
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.leverage = leverage
        self.entry_time = datetime.now()
        self.exit_time: Optional[datetime] = None
        self.exit_price: Optional[float] = None
        self.pnl: float = 0.0
        self.status = OrderStatus.OPEN
    
    def calculate_unrealized_pnl(self, current_price: float) -> float:
        """
        Calculate unrealized PnL
        
        Args:
            current_price: Current market price
            
        Returns:
            Unrealized PnL
        """
        if self.side == 'buy':
            pnl = (current_price - self.entry_price) * self.size
        else:  # sell
            pnl = (self.entry_price - current_price) * self.size
        
        return pnl
    
    def close(self, exit_price: float) -> float:
        """
        Close position
        
        Args:
            exit_price: Exit price
            
        Returns:
            Realized PnL
        """
        self.exit_price = exit_price
        self.exit_time = datetime.now()
        self.pnl = self.calculate_unrealized_pnl(exit_price)
        self.status = OrderStatus.FILLED
        
        return self.pnl
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert position to dictionary"""
        return {
            'order_id': self.order_id,
            'symbol': self.symbol,
            'side': self.side,
            'size': self.size,
            'entry_price': self.entry_price,
            'exit_price': self.exit_price,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'leverage': self.leverage,
            'entry_time': self.entry_time.isoformat(),
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
            'pnl': self.pnl,
            'status': self.status.value
        }


class ExecutionEngine:
    """Manages trade execution and position tracking"""
    
    def __init__(
        self,
        api_client: KuCoinFuturesClient,
        risk_manager: RiskManager,
        config: Dict[str, Any]
    ):
        """
        Initialize execution engine
        
        Args:
            api_client: KuCoin API client
            risk_manager: Risk manager
            config: Configuration
        """
        self.api_client = api_client
        self.risk_manager = risk_manager
        self.config = config
        self.logger = get_logger()
        
        # Position tracking
        self.open_positions: Dict[str, Position] = {}
        self.closed_positions: List[Position] = []
        
        # Configuration
        self.symbol = config.get('symbol', 'XBTUSDTM')
        self.max_positions = config.get('max_positions', 3)
        
        self.logger.info("Execution Engine initialized")
    
    def execute_signal(
        self,
        signal: Dict[str, Any],
        account_balance: float
    ) -> Optional[Position]:
        """
        Execute a trading signal
        
        Args:
            signal: Trading signal
            account_balance: Current account balance
            
        Returns:
            Position object or None
        """
        action = signal.get('action')
        
        if action == 'hold':
            return None
        
        # Check if we can open more positions
        if len(self.open_positions) >= self.max_positions:
            self.logger.warning(f"Maximum positions ({self.max_positions}) reached")
            return None
        
        # Extract signal parameters
        entry_price = signal.get('entry_price', 0)
        stop_loss = signal.get('stop_loss', 0)
        take_profit = signal.get('take_profit', 0)
        confidence = signal.get('confidence', 0)
        
        # Check risk-reward ratio
        should_take, reason = self.risk_manager.should_take_trade(
            entry_price, stop_loss, take_profit, confidence
        )
        
        if not should_take:
            self.logger.info(f"Trade rejected: {reason}")
            return None
        
        # Calculate position size
        position_size = self.risk_manager.calculate_position_size(
            account_balance, entry_price, stop_loss
        )
        
        if position_size <= 0:
            self.logger.warning("Invalid position size calculated")
            return None
        
        # Calculate optimal leverage
        leverage = self.risk_manager.get_optimal_leverage(
            account_balance, position_size, entry_price
        )
        
        # Validate trade
        is_valid, validation_msg = self.risk_manager.validate_trade(
            account_balance, position_size, entry_price, leverage
        )
        
        if not is_valid:
            self.logger.warning(f"Trade validation failed: {validation_msg}")
            return None
        
        # Place order
        side = 'buy' if action == 'buy' else 'sell'
        
        self.logger.trade(
            f"Placing {action} order: {position_size} contracts @ {entry_price:.2f} "
            f"(SL: {stop_loss:.2f}, TP: {take_profit:.2f}, Leverage: {leverage}x)"
        )
        
        order_id = self.api_client.place_order(
            symbol=self.symbol,
            side=side,
            order_type='market',
            size=position_size,
            leverage=leverage,
            stop_loss=stop_loss,
            take_profit=take_profit
        )
        
        if not order_id:
            self.logger.error("Failed to place order")
            return None
        
        # Create position
        position = Position(
            order_id=order_id,
            symbol=self.symbol,
            side=side,
            size=position_size,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            leverage=leverage
        )
        
        # Track position
        self.open_positions[order_id] = position
        
        self.logger.trade(f"Position opened: {order_id}")
        
        return position
    
    def close_position(
        self,
        order_id: str,
        current_price: float,
        reason: str = "Manual close"
    ) -> Optional[float]:
        """
        Close a position
        
        Args:
            order_id: Order ID to close
            current_price: Current market price
            reason: Reason for closing
            
        Returns:
            Realized PnL or None
        """
        if order_id not in self.open_positions:
            self.logger.warning(f"Position {order_id} not found")
            return None
        
        position = self.open_positions[order_id]
        
        # Place closing order (opposite side)
        close_side = 'sell' if position.side == 'buy' else 'buy'
        
        self.logger.trade(f"Closing position {order_id}: {reason}")
        
        close_order_id = self.api_client.place_order(
            symbol=self.symbol,
            side=close_side,
            order_type='market',
            size=position.size
        )
        
        if not close_order_id:
            self.logger.error(f"Failed to close position {order_id}")
            return None
        
        # Calculate PnL
        pnl = position.close(current_price)
        
        # Record trade with risk manager
        self.risk_manager.record_trade(pnl)
        
        # Remove trailing stop
        self.risk_manager.remove_trailing_stop(order_id)
        
        # Move to closed positions
        self.closed_positions.append(position)
        del self.open_positions[order_id]
        
        self.logger.trade(
            f"Position closed: {order_id} | PnL: ${pnl:.2f} | "
            f"Duration: {(position.exit_time - position.entry_time).total_seconds():.0f}s"
        )
        
        return pnl
    
    def update_positions(self, current_price: float) -> None:
        """
        Update all open positions (check stops, update trailing stops)
        
        Args:
            current_price: Current market price
        """
        positions_to_close = []
        
        for order_id, position in self.open_positions.items():
            # Calculate unrealized PnL
            unrealized_pnl = position.calculate_unrealized_pnl(current_price)
            
            # Check stop loss
            if position.side == 'buy' and current_price <= position.stop_loss:
                positions_to_close.append((order_id, "Stop loss hit"))
            elif position.side == 'sell' and current_price >= position.stop_loss:
                positions_to_close.append((order_id, "Stop loss hit"))
            
            # Check take profit
            elif position.side == 'buy' and current_price >= position.take_profit:
                positions_to_close.append((order_id, "Take profit hit"))
            elif position.side == 'sell' and current_price <= position.take_profit:
                positions_to_close.append((order_id, "Take profit hit"))
            
            # Update trailing stop
            else:
                new_stop = self.risk_manager.update_trailing_stop(
                    order_id, position.entry_price, current_price, position.side
                )
                
                if new_stop:
                    position.stop_loss = new_stop
                
                # Check if trailing stop triggered
                if self.risk_manager.check_stop_triggered(order_id, current_price, position.side):
                    positions_to_close.append((order_id, "Trailing stop triggered"))
        
        # Close positions that hit stops/targets
        for order_id, reason in positions_to_close:
            self.close_position(order_id, current_price, reason)
    
    def close_all_positions(self, current_price: float, reason: str = "Close all") -> None:
        """
        Close all open positions
        
        Args:
            current_price: Current market price
            reason: Reason for closing
        """
        order_ids = list(self.open_positions.keys())
        
        for order_id in order_ids:
            self.close_position(order_id, current_price, reason)
        
        self.logger.info("All positions closed")
    
    def get_open_position_count(self) -> int:
        """Get number of open positions"""
        return len(self.open_positions)
    
    def get_total_exposure(self) -> float:
        """
        Calculate total exposure from open positions
        
        Returns:
            Total exposure value
        """
        total = 0.0
        
        for position in self.open_positions.values():
            total += position.size * position.entry_price
        
        return total
    
    def get_unrealized_pnl(self, current_price: float) -> float:
        """
        Get total unrealized PnL
        
        Args:
            current_price: Current market price
            
        Returns:
            Total unrealized PnL
        """
        total_pnl = 0.0
        
        for position in self.open_positions.values():
            total_pnl += position.calculate_unrealized_pnl(current_price)
        
        return total_pnl
    
    def get_realized_pnl(self) -> float:
        """
        Get total realized PnL from closed positions
        
        Returns:
            Total realized PnL
        """
        return sum(pos.pnl for pos in self.closed_positions)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics
        
        Returns:
            Dictionary of performance metrics
        """
        total_trades = len(self.closed_positions)
        
        if total_trades == 0:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0.0,
                'total_pnl': 0.0,
                'average_pnl': 0.0,
                'best_trade': 0.0,
                'worst_trade': 0.0
            }
        
        winning_trades = sum(1 for pos in self.closed_positions if pos.pnl > 0)
        losing_trades = sum(1 for pos in self.closed_positions if pos.pnl < 0)
        
        total_pnl = self.get_realized_pnl()
        average_pnl = total_pnl / total_trades
        
        best_trade = max(pos.pnl for pos in self.closed_positions)
        worst_trade = min(pos.pnl for pos in self.closed_positions)
        
        win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0.0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'average_pnl': average_pnl,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'open_positions': len(self.open_positions)
        }
