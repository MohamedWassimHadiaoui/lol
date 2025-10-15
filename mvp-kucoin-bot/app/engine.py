"""
Trading engine that coordinates strategies, RL agent, risk management, and execution
"""
import time
import numpy as np
from typing import Dict, List, Optional
from .data import data_manager
from .strategies import strategy_manager
from .risk import risk_manager
from .rl import agent
from .broker import broker

class TradingEngine:
    """Main trading engine"""
    
    def __init__(self):
        self.running = False
        self.symbols = []
        self.open_positions = {}  # symbol -> position dict
        self.trade_log = []  # List of completed trades
        self.last_update_time = {}  # symbol -> last update timestamp
        self.min_update_interval = 60  # Minimum seconds between updates per symbol
        
        print("Trading engine initialized")
    
    def set_symbols(self, symbols: List[str]):
        """Set trading symbols"""
        self.symbols = symbols
        print(f"Trading symbols set: {symbols}")
    
    def start(self):
        """Start the trading engine"""
        self.running = True
        print("Trading engine started")
    
    def stop(self):
        """Stop the trading engine"""
        self.running = False
        print("Trading engine stopped")
        
        # Save RL agent
        if agent:
            agent.save()
    
    def process_symbol(self, symbol: str) -> Dict:
        """
        Process a single symbol through the complete trading pipeline
        
        Returns:
            Dictionary with processing results
        """
        try:
            # Check if enough time has passed since last update
            current_time = time.time()
            last_update = self.last_update_time.get(symbol, 0)
            
            if current_time - last_update < self.min_update_interval:
                return {"symbol": symbol, "action": "skipped", "reason": "rate_limited"}
            
            # Update data
            if not data_manager.update_symbol_data(symbol):
                return {"symbol": symbol, "action": "error", "reason": "data_update_failed"}
            
            # Get latest bars
            bars = data_manager.get_bars(symbol, 50)  # Get last 50 bars for analysis
            if len(bars) < 20:  # Need minimum bars for strategies
                return {"symbol": symbol, "action": "skipped", "reason": "insufficient_data"}
            
            # Get current price
            current_price = data_manager.get_latest_price(symbol)
            if current_price is None:
                return {"symbol": symbol, "action": "error", "reason": "no_current_price"}
            
            # Get current position
            current_position = self.open_positions.get(symbol)
            
            # Check stop loss / take profit for existing positions
            if current_position:
                stop_result = self._check_stop_take(symbol, current_position, current_price)
                if stop_result.get('closed'):
                    return stop_result
                
                # Update trailing stop if enabled
                self._update_trailing_stop(symbol, current_position, current_price)
            
            # Generate strategy signals
            signals = strategy_manager.get_all_signals(bars)
            
            # Get RL agent action
            if agent:
                state = agent.get_state(bars, signals, current_position)
                action_idx = agent.act(state)
                action = agent.get_action_name(action_idx)
            else:
                # Fallback to consensus signal if no agent
                action = strategy_manager.get_consensus_signal(bars)
            
            # Process action
            result = self._execute_action(symbol, action, current_price, bars, signals, current_position)
            
            # Update last update time
            self.last_update_time[symbol] = current_time
            
            return result
            
        except Exception as e:
            print(f"Error processing {symbol}: {e}")
            return {"symbol": symbol, "action": "error", "reason": str(e)}
    
    def _check_stop_take(self, symbol: str, position: Dict, current_price: float) -> Dict:
        """Check if stop loss or take profit is hit"""
        stop_take_result = risk_manager.check_stop_take_hit(position, current_price)
        
        if stop_take_result:
            # Close position
            close_result = broker.close_position(symbol)
            
            if close_result.get('success'):
                # Calculate realized PnL
                realized_pnl = risk_manager.calculate_realized_pnl(
                    position['entry_price'],
                    current_price,
                    position['size'],
                    position['side']
                )
                
                # Log trade
                trade = {
                    'timestamp': time.time(),
                    'symbol': symbol,
                    'side': position['side'],
                    'size': position['size'],
                    'entry_price': position['entry_price'],
                    'exit_price': current_price,
                    'pnl': realized_pnl,
                    'exit_reason': 'stop_loss' if stop_take_result == 'STOP' else 'take_profit'
                }
                self.trade_log.append(trade)
                
                # Remove from open positions
                del self.open_positions[symbol]
                
                # Train RL agent
                if agent:
                    # Create next state (no position)
                    bars = data_manager.get_bars(symbol, 50)
                    signals = strategy_manager.get_all_signals(bars)
                    next_state = agent.get_state(bars, signals, None)
                    
                    # Calculate reward
                    reward = agent.calculate_reward(position, None, realized_pnl)
                    
                    # Remember experience (simplified - using last known state)
                    if hasattr(position, '_last_state') and hasattr(position, '_last_action'):
                        agent.remember(
                            position._last_state,
                            position._last_action,
                            reward,
                            next_state,
                            True  # Done = True for closed position
                        )
                        agent.replay()
                
                print(f"Position closed by {stop_take_result}: {symbol} PnL: ${realized_pnl:.2f}")
                
                return {
                    "symbol": symbol,
                    "action": "position_closed",
                    "reason": stop_take_result,
                    "pnl": realized_pnl,
                    "closed": True
                }
            else:
                print(f"Failed to close position for {symbol}: {close_result.get('error')}")
        
        return {"closed": False}
    
    def _update_trailing_stop(self, symbol: str, position: Dict, current_price: float):
        """Update trailing stop loss"""
        new_stop = risk_manager.update_trailing_stop(position, current_price)
        if new_stop:
            position['stop_loss'] = new_stop
            print(f"Trailing stop updated for {symbol}: {new_stop:.4f}")
            
            # Update in broker if it supports it
            if hasattr(broker, 'update_position_stops'):
                broker.update_position_stops(symbol, stop_loss=new_stop)
    
    def _execute_action(self, symbol: str, action: str, current_price: float, 
                       bars: List[List], signals: Dict, current_position: Optional[Dict]) -> Dict:
        """Execute trading action"""
        
        if action == "HOLD" or action is None:
            return {"symbol": symbol, "action": "hold"}
        
        # Check if action conflicts with current position
        if current_position:
            current_side = current_position['side']
            
            if action == current_side:
                # Same direction - hold
                return {"symbol": symbol, "action": "hold", "reason": "same_direction"}
            else:
                # Opposite direction - close current position first
                close_result = broker.close_position(symbol)
                
                if close_result.get('success'):
                    # Calculate realized PnL
                    realized_pnl = risk_manager.calculate_realized_pnl(
                        current_position['entry_price'],
                        current_price,
                        current_position['size'],
                        current_position['side']
                    )
                    
                    # Log trade
                    trade = {
                        'timestamp': time.time(),
                        'symbol': symbol,
                        'side': current_position['side'],
                        'size': current_position['size'],
                        'entry_price': current_position['entry_price'],
                        'exit_price': current_price,
                        'pnl': realized_pnl,
                        'exit_reason': 'strategy_reversal'
                    }
                    self.trade_log.append(trade)
                    
                    # Remove from open positions
                    del self.open_positions[symbol]
                    
                    print(f"Position closed for reversal: {symbol} PnL: ${realized_pnl:.2f}")
                else:
                    return {"symbol": symbol, "action": "error", "reason": "failed_to_close_position"}
        
        # Open new position
        return self._open_position(symbol, action, current_price, bars, signals)
    
    def _open_position(self, symbol: str, side: str, current_price: float, 
                      bars: List[List], signals: Dict) -> Dict:
        """Open new position"""
        
        # Calculate stop loss and take profit
        stop_loss, take_profit = risk_manager.calculate_stop_take_prices(current_price, side)
        
        # Calculate position size
        equity = broker.get_equity()
        position_size = risk_manager.calculate_position_size(equity, current_price, stop_loss)
        
        # Validate trade
        if not risk_manager.validate_trade(equity, position_size, current_price):
            return {"symbol": symbol, "action": "rejected", "reason": "risk_validation_failed"}
        
        # Place order
        order_result = broker.place_order(symbol, side, position_size, current_price)
        
        if order_result.get('success'):
            # Create position record
            position = {
                'symbol': symbol,
                'side': side,
                'size': position_size,
                'entry_price': current_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'timestamp': time.time()
            }
            
            # Store position
            self.open_positions[symbol] = position
            
            # Update broker stops if supported
            if hasattr(broker, 'update_position_stops'):
                broker.update_position_stops(symbol, stop_loss, take_profit)
            
            # Store state and action for RL agent
            if agent:
                state = agent.get_state(bars, signals, None)  # State before position
                action_idx = 1 if side == "BUY" else 2
                position._last_state = state
                position._last_action = action_idx
            
            print(f"Position opened: {side} {position_size} {symbol} @ {current_price:.4f}")
            print(f"  Stop Loss: {stop_loss:.4f}, Take Profit: {take_profit:.4f}")
            
            return {
                "symbol": symbol,
                "action": "position_opened",
                "side": side,
                "size": position_size,
                "price": current_price
            }
        else:
            error = order_result.get('error', 'Unknown error')
            print(f"Failed to open position for {symbol}: {error}")
            return {"symbol": symbol, "action": "error", "reason": error}
    
    def get_open_positions(self) -> Dict:
        """Get all open positions with current PnL"""
        positions_with_pnl = {}
        
        for symbol, position in self.open_positions.items():
            current_price = data_manager.get_latest_price(symbol)
            if current_price:
                unrealized_pnl = risk_manager.calculate_pnl(position, current_price)
                position_copy = position.copy()
                position_copy['current_price'] = current_price
                position_copy['unrealized_pnl'] = unrealized_pnl
                positions_with_pnl[symbol] = position_copy
            else:
                positions_with_pnl[symbol] = position
        
        return positions_with_pnl
    
    def get_trade_log(self, limit: int = 10) -> List[Dict]:
        """Get recent trades"""
        return self.trade_log[-limit:] if self.trade_log else []
    
    def get_stats(self) -> Dict:
        """Get engine statistics"""
        total_trades = len(self.trade_log)
        winning_trades = sum(1 for trade in self.trade_log if trade.get('pnl', 0) > 0)
        total_pnl = sum(trade.get('pnl', 0) for trade in self.trade_log)
        
        return {
            'running': self.running,
            'symbols_count': len(self.symbols),
            'open_positions': len(self.open_positions),
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'win_rate': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
            'total_pnl': total_pnl,
            'avg_pnl_per_trade': (total_pnl / total_trades) if total_trades > 0 else 0
        }

# Global engine instance
engine = TradingEngine()