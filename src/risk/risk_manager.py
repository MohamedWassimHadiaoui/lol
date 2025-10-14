"""
Risk management system for the trading bot
"""
import numpy as np
import pandas as pd
from typing import Dict, Optional, Tuple, List
from datetime import datetime, timedelta
from loguru import logger

from ..strategies.base_strategy import TradingSignal, SignalType
from ..config.settings import settings


class RiskManager:
    """
    Comprehensive risk management system
    
    This class handles position sizing, stop-loss management, take-profit levels,
    drawdown protection, and overall portfolio risk monitoring.
    """
    
    def __init__(self, initial_balance: float):
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.max_balance = initial_balance
        
        # Risk parameters
        self.max_risk_per_trade = settings.trading.risk_per_trade
        self.max_position_size = settings.trading.max_position_size
        self.max_daily_loss = 0.05  # 5% max daily loss
        self.max_drawdown = 0.15    # 15% max drawdown
        
        # Position tracking
        self.current_positions = {}
        self.daily_pnl = 0.0
        self.last_reset_date = datetime.now().date()
        
        # Risk metrics
        self.total_trades = 0
        self.winning_trades = 0
        self.total_pnl = 0.0
        self.max_consecutive_losses = 0
        self.current_consecutive_losses = 0
        
        # Emergency stops
        self.emergency_stop_active = False
        self.trading_halted = False
        
        logger.info(f"Risk Manager initialized with balance: ${initial_balance:,.2f}")
    
    def calculate_position_size(self, signal: TradingSignal, current_price: float, 
                              balance: float, atr: float = None) -> Dict:
        """
        Calculate optimal position size based on risk parameters
        
        Args:
            signal: Trading signal with confidence and stop loss
            current_price: Current market price
            balance: Available balance
            atr: Average True Range for volatility-based sizing
            
        Returns:
            Dictionary with position size and risk metrics
        """
        try:
            if signal.signal_type == SignalType.HOLD:
                return {'position_size': 0, 'risk_amount': 0, 'risk_percentage': 0}
            
            # Check if trading is halted
            if self.trading_halted:
                logger.warning("Trading is halted due to risk limits")
                return {'position_size': 0, 'risk_amount': 0, 'risk_percentage': 0, 'reason': 'trading_halted'}
            
            # Calculate risk amount
            risk_amount = balance * self.max_risk_per_trade
            
            # Adjust risk based on confidence
            confidence_multiplier = min(signal.confidence * 1.5, 1.0)
            adjusted_risk = risk_amount * confidence_multiplier
            
            # Calculate stop loss distance
            if signal.stop_loss:
                stop_distance = abs(current_price - signal.stop_loss) / current_price
            else:
                # Use ATR-based stop loss if available
                if atr:
                    stop_distance = (atr * 2) / current_price
                else:
                    stop_distance = 0.02  # Default 2% stop loss
            
            # Calculate base position size
            if stop_distance > 0:
                position_value = adjusted_risk / stop_distance
                position_size = position_value / current_price
            else:
                position_size = 0
            
            # Apply maximum position size limit
            max_position_value = balance * self.max_position_size
            max_position_size = max_position_value / current_price
            position_size = min(position_size, max_position_size)
            
            # Apply volatility adjustment
            if atr:
                volatility_adjustment = self._calculate_volatility_adjustment(atr, current_price)
                position_size *= volatility_adjustment
            
            # Apply consecutive loss adjustment
            if self.current_consecutive_losses > 0:
                loss_adjustment = max(0.5, 1.0 - (self.current_consecutive_losses * 0.1))
                position_size *= loss_adjustment
            
            # Apply drawdown protection
            current_drawdown = self._calculate_current_drawdown()
            if current_drawdown > 0.05:  # 5% drawdown
                drawdown_adjustment = max(0.3, 1.0 - (current_drawdown * 2))
                position_size *= drawdown_adjustment
            
            # Ensure minimum position size
            min_position_value = balance * 0.001  # 0.1% minimum
            min_position_size = min_position_value / current_price
            
            if position_size < min_position_size:
                position_size = 0  # Too small to trade
            
            # Calculate final risk metrics
            final_position_value = position_size * current_price
            final_risk_amount = final_position_value * stop_distance
            final_risk_percentage = final_risk_amount / balance
            
            return {
                'position_size': position_size,
                'position_value': final_position_value,
                'risk_amount': final_risk_amount,
                'risk_percentage': final_risk_percentage,
                'stop_distance': stop_distance,
                'confidence_multiplier': confidence_multiplier,
                'volatility_adjustment': volatility_adjustment if atr else 1.0,
                'drawdown_adjustment': drawdown_adjustment if current_drawdown > 0.05 else 1.0
            }
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return {'position_size': 0, 'risk_amount': 0, 'risk_percentage': 0, 'error': str(e)}
    
    def _calculate_volatility_adjustment(self, atr: float, current_price: float) -> float:
        """Calculate position size adjustment based on volatility"""
        try:
            volatility_ratio = atr / current_price
            
            # Reduce position size in high volatility
            if volatility_ratio > 0.03:  # High volatility (>3%)
                return 0.7
            elif volatility_ratio > 0.02:  # Medium volatility (2-3%)
                return 0.85
            elif volatility_ratio < 0.01:  # Low volatility (<1%)
                return 1.2
            else:
                return 1.0
                
        except Exception as e:
            logger.error(f"Error calculating volatility adjustment: {e}")
            return 1.0
    
    def validate_trade(self, signal: TradingSignal, position_size: float, 
                      current_price: float) -> Dict:
        """
        Validate if a trade should be executed based on risk rules
        
        Returns:
            Dictionary with validation result and reasons
        """
        try:
            validation_result = {
                'approved': True,
                'reasons': [],
                'warnings': []
            }
            
            # Check if trading is halted
            if self.trading_halted:
                validation_result['approved'] = False
                validation_result['reasons'].append('Trading is halted due to risk limits')
                return validation_result
            
            # Check daily loss limit
            if self.daily_pnl < -self.max_daily_loss * self.current_balance:
                validation_result['approved'] = False
                validation_result['reasons'].append('Daily loss limit exceeded')
            
            # Check maximum drawdown
            current_drawdown = self._calculate_current_drawdown()
            if current_drawdown > self.max_drawdown:
                validation_result['approved'] = False
                validation_result['reasons'].append('Maximum drawdown exceeded')
            
            # Check position size limits
            position_value = position_size * current_price
            if position_value > self.current_balance * self.max_position_size:
                validation_result['approved'] = False
                validation_result['reasons'].append('Position size exceeds maximum limit')
            
            # Check minimum confidence
            if signal.confidence < 0.3:
                validation_result['approved'] = False
                validation_result['reasons'].append('Signal confidence too low')
            
            # Check for overconcentration
            if len(self.current_positions) >= 5:  # Max 5 concurrent positions
                validation_result['warnings'].append('High number of concurrent positions')
            
            # Check consecutive losses
            if self.current_consecutive_losses >= 5:
                validation_result['warnings'].append('High consecutive losses - consider reducing size')
            
            # Emergency stop check
            if self.emergency_stop_active:
                validation_result['approved'] = False
                validation_result['reasons'].append('Emergency stop is active')
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating trade: {e}")
            return {'approved': False, 'reasons': [f'Validation error: {str(e)}']}
    
    def update_position(self, position_id: str, entry_price: float, position_size: float,
                       signal: TradingSignal, current_price: float):
        """Update or create position tracking"""
        try:
            self.current_positions[position_id] = {
                'entry_price': entry_price,
                'position_size': position_size,
                'signal_type': signal.signal_type,
                'stop_loss': signal.stop_loss,
                'take_profit': signal.take_profit,
                'entry_time': datetime.now(),
                'unrealized_pnl': self._calculate_unrealized_pnl(
                    entry_price, current_price, position_size, signal.signal_type
                )
            }
            
            logger.info(f"Position {position_id} updated: {signal.signal_type.value} "
                       f"{position_size:.4f} @ {entry_price:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating position: {e}")
    
    def close_position(self, position_id: str, exit_price: float) -> Dict:
        """Close position and update risk metrics"""
        try:
            if position_id not in self.current_positions:
                logger.warning(f"Position {position_id} not found")
                return {}
            
            position = self.current_positions[position_id]
            
            # Calculate realized PnL
            pnl = self._calculate_realized_pnl(
                position['entry_price'], exit_price, 
                position['position_size'], position['signal_type']
            )
            
            # Update metrics
            self.total_trades += 1
            self.total_pnl += pnl
            self.daily_pnl += pnl
            self.current_balance += pnl
            
            if pnl > 0:
                self.winning_trades += 1
                self.current_consecutive_losses = 0
            else:
                self.current_consecutive_losses += 1
                self.max_consecutive_losses = max(
                    self.max_consecutive_losses, self.current_consecutive_losses
                )
            
            # Update max balance
            if self.current_balance > self.max_balance:
                self.max_balance = self.current_balance
            
            # Remove position
            closed_position = self.current_positions.pop(position_id)
            
            # Check risk limits after trade
            self._check_risk_limits()
            
            trade_result = {
                'position_id': position_id,
                'pnl': pnl,
                'return_percentage': pnl / (position['entry_price'] * position['position_size']),
                'hold_time': datetime.now() - position['entry_time'],
                'entry_price': position['entry_price'],
                'exit_price': exit_price,
                'position_size': position['position_size']
            }
            
            logger.info(f"Position {position_id} closed: PnL ${pnl:.2f}")
            return trade_result
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return {}
    
    def check_stop_loss_take_profit(self, current_prices: Dict[str, float]) -> List[Dict]:
        """Check if any positions should be closed due to stop loss or take profit"""
        try:
            positions_to_close = []
            
            for position_id, position in self.current_positions.items():
                current_price = current_prices.get(position_id)
                if not current_price:
                    continue
                
                should_close = False
                close_reason = ""
                
                # Check stop loss
                if position['stop_loss']:
                    if position['signal_type'] == SignalType.BUY:
                        if current_price <= position['stop_loss']:
                            should_close = True
                            close_reason = "stop_loss"
                    else:  # SELL
                        if current_price >= position['stop_loss']:
                            should_close = True
                            close_reason = "stop_loss"
                
                # Check take profit
                if not should_close and position['take_profit']:
                    if position['signal_type'] == SignalType.BUY:
                        if current_price >= position['take_profit']:
                            should_close = True
                            close_reason = "take_profit"
                    else:  # SELL
                        if current_price <= position['take_profit']:
                            should_close = True
                            close_reason = "take_profit"
                
                if should_close:
                    positions_to_close.append({
                        'position_id': position_id,
                        'current_price': current_price,
                        'reason': close_reason,
                        'position': position
                    })
            
            return positions_to_close
            
        except Exception as e:
            logger.error(f"Error checking stop loss/take profit: {e}")
            return []
    
    def update_trailing_stops(self, current_prices: Dict[str, float]):
        """Update trailing stop losses for open positions"""
        try:
            for position_id, position in self.current_positions.items():
                current_price = current_prices.get(position_id)
                if not current_price or not position['stop_loss']:
                    continue
                
                # Calculate trailing stop
                if position['signal_type'] == SignalType.BUY:
                    # For long positions, move stop loss up
                    new_stop = current_price * 0.98  # 2% trailing stop
                    if new_stop > position['stop_loss']:
                        position['stop_loss'] = new_stop
                        logger.debug(f"Trailing stop updated for {position_id}: {new_stop:.2f}")
                
                else:  # SELL
                    # For short positions, move stop loss down
                    new_stop = current_price * 1.02  # 2% trailing stop
                    if new_stop < position['stop_loss']:
                        position['stop_loss'] = new_stop
                        logger.debug(f"Trailing stop updated for {position_id}: {new_stop:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating trailing stops: {e}")
    
    def _calculate_unrealized_pnl(self, entry_price: float, current_price: float,
                                position_size: float, signal_type: SignalType) -> float:
        """Calculate unrealized PnL for a position"""
        try:
            if signal_type == SignalType.BUY:
                return position_size * (current_price - entry_price)
            else:  # SELL
                return position_size * (entry_price - current_price)
        except Exception as e:
            logger.error(f"Error calculating unrealized PnL: {e}")
            return 0.0
    
    def _calculate_realized_pnl(self, entry_price: float, exit_price: float,
                              position_size: float, signal_type: SignalType) -> float:
        """Calculate realized PnL for a closed position"""
        try:
            if signal_type == SignalType.BUY:
                return position_size * (exit_price - entry_price)
            else:  # SELL
                return position_size * (entry_price - exit_price)
        except Exception as e:
            logger.error(f"Error calculating realized PnL: {e}")
            return 0.0
    
    def _calculate_current_drawdown(self) -> float:
        """Calculate current drawdown from peak"""
        try:
            if self.max_balance <= 0:
                return 0.0
            return max(0.0, (self.max_balance - self.current_balance) / self.max_balance)
        except Exception as e:
            logger.error(f"Error calculating drawdown: {e}")
            return 0.0
    
    def _check_risk_limits(self):
        """Check and enforce risk limits"""
        try:
            # Check daily loss limit
            if self.daily_pnl < -self.max_daily_loss * self.initial_balance:
                self.trading_halted = True
                logger.warning("Trading halted: Daily loss limit exceeded")
            
            # Check maximum drawdown
            current_drawdown = self._calculate_current_drawdown()
            if current_drawdown > self.max_drawdown:
                self.emergency_stop_active = True
                logger.critical("Emergency stop activated: Maximum drawdown exceeded")
            
            # Check consecutive losses
            if self.current_consecutive_losses >= 10:
                self.trading_halted = True
                logger.warning("Trading halted: Too many consecutive losses")
            
        except Exception as e:
            logger.error(f"Error checking risk limits: {e}")
    
    def reset_daily_limits(self):
        """Reset daily limits (call at start of each trading day)"""
        try:
            current_date = datetime.now().date()
            if current_date > self.last_reset_date:
                self.daily_pnl = 0.0
                self.last_reset_date = current_date
                
                # Reset trading halt if it was due to daily limits
                if self.trading_halted and not self.emergency_stop_active:
                    self.trading_halted = False
                    logger.info("Daily limits reset, trading resumed")
                
        except Exception as e:
            logger.error(f"Error resetting daily limits: {e}")
    
    def get_risk_metrics(self) -> Dict:
        """Get comprehensive risk metrics"""
        try:
            # Calculate total unrealized PnL
            total_unrealized_pnl = sum(
                pos.get('unrealized_pnl', 0) for pos in self.current_positions.values()
            )
            
            # Calculate portfolio value
            portfolio_value = self.current_balance + total_unrealized_pnl
            
            return {
                'current_balance': self.current_balance,
                'portfolio_value': portfolio_value,
                'total_pnl': self.total_pnl,
                'daily_pnl': self.daily_pnl,
                'unrealized_pnl': total_unrealized_pnl,
                'current_drawdown': self._calculate_current_drawdown(),
                'max_drawdown_limit': self.max_drawdown,
                'total_trades': self.total_trades,
                'winning_trades': self.winning_trades,
                'win_rate': self.winning_trades / max(self.total_trades, 1),
                'current_consecutive_losses': self.current_consecutive_losses,
                'max_consecutive_losses': self.max_consecutive_losses,
                'open_positions': len(self.current_positions),
                'trading_halted': self.trading_halted,
                'emergency_stop_active': self.emergency_stop_active,
                'risk_per_trade': self.max_risk_per_trade,
                'max_position_size': self.max_position_size
            }
            
        except Exception as e:
            logger.error(f"Error getting risk metrics: {e}")
            return {}
    
    def get_position_summary(self) -> List[Dict]:
        """Get summary of all open positions"""
        try:
            summary = []
            for position_id, position in self.current_positions.items():
                summary.append({
                    'position_id': position_id,
                    'signal_type': position['signal_type'].value,
                    'entry_price': position['entry_price'],
                    'position_size': position['position_size'],
                    'stop_loss': position['stop_loss'],
                    'take_profit': position['take_profit'],
                    'entry_time': position['entry_time'],
                    'unrealized_pnl': position.get('unrealized_pnl', 0)
                })
            return summary
        except Exception as e:
            logger.error(f"Error getting position summary: {e}")
            return []
    
    def force_close_all_positions(self) -> bool:
        """Force close all positions (emergency function)"""
        try:
            self.current_positions.clear()
            self.emergency_stop_active = True
            logger.critical("All positions force closed - emergency stop activated")
            return True
        except Exception as e:
            logger.error(f"Error force closing positions: {e}")
            return False
    
    def reset_emergency_stop(self):
        """Reset emergency stop (manual intervention required)"""
        try:
            self.emergency_stop_active = False
            self.trading_halted = False
            self.current_consecutive_losses = 0
            logger.info("Emergency stop reset - trading can resume")
        except Exception as e:
            logger.error(f"Error resetting emergency stop: {e}")