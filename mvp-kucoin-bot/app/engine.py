"""
Trading engine: orchestrates strategies, RL agent, risk management, and order execution
"""
import time
from typing import Dict, Optional, List
from app import data, risk, config
from app.strategies import get_all_strategies
from app.rl import DQNAgent, build_state, action_to_string


class TradingEngine:
    """
    Main trading engine that runs the trading loop.
    """
    
    def __init__(self, broker, agent: DQNAgent):
        self.broker = broker
        self.agent = agent
        self.strategies = get_all_strategies()
        
        # Track previous states for RL
        self.prev_states: Dict[str, any] = {}
        
        print(f"🚀 Trading Engine initialized with {len(self.strategies)} strategies")
    
    def process_symbol(self, symbol: str):
        """
        Process one tick for a symbol:
        1. Fetch latest bars
        2. Run strategies
        3. Build state and get agent action
        4. Execute trade logic
        5. Check SL/TP for existing positions
        """
        try:
            # Get bars
            bars = data.get_bars(symbol)
            if len(bars) < config.MAX_BARS * 0.5:  # Need at least half the bars
                return
            
            latest_bar = bars[-1]
            current_price = latest_bar[4]  # close price
            
            # Get current position
            position = self.broker.get_position(symbol)
            
            # Update position with current price
            if position:
                self.broker.update_position(symbol, current_price)
                
                # Check SL/TP
                sl_tp_result = risk.check_sl_tp(
                    current_price,
                    position.entry_price,
                    position.side,
                    position.stop_loss,
                    position.take_profit
                )
                
                if sl_tp_result:
                    reason = "Stop Loss" if sl_tp_result == "SL" else "Take Profit"
                    pnl = self.broker.close_position(symbol, current_price, reason)
                    
                    # RL: Record transition with reward
                    if symbol in self.prev_states:
                        prev_state = self.prev_states[symbol]["state"]
                        prev_action = self.prev_states[symbol]["action"]
                        
                        # Build next state (now flat)
                        signal_dict = {k: None for k in self.strategies.keys()}
                        next_state = build_state(bars, signal_dict, None)
                        
                        # Reward: scaled PnL
                        reward = self._calculate_reward(pnl)
                        
                        self.agent.remember(prev_state, prev_action, reward, next_state, True)
                        self.agent.replay()
                        
                        del self.prev_states[symbol]
                    
                    return
                
                # Update trailing stop if enabled
                if config.TRAILING_STOP:
                    new_stop = risk.update_trailing_stop(
                        current_price,
                        position.entry_price,
                        position.side,
                        position.stop_loss,
                        position.highest_price,
                        position.lowest_price
                    )
                    position.stop_loss = new_stop
            
            # Run strategies
            strategy_signals = {}
            for name, strategy in self.strategies.items():
                signal = strategy.generate_signal(bars)
                strategy_signals[name] = signal
            
            # Build state
            current_position_side = position.side if position else None
            state = build_state(bars, strategy_signals, current_position_side)
            
            # Agent action
            action = self.agent.act(state)
            action_str = action_to_string(action)
            
            # Execute action
            if action_str == "HOLD":
                # Do nothing
                pass
            
            elif action_str == "BUY":
                if not position:
                    # Open new BUY position
                    self._open_position(symbol, "BUY", current_price, bars, state, action)
                elif position.side == "SELL":
                    # Close SELL position
                    pnl = self.broker.close_position(symbol, current_price, "Agent Signal")
                    
                    # RL: Record transition
                    if symbol in self.prev_states:
                        prev_state = self.prev_states[symbol]["state"]
                        prev_action = self.prev_states[symbol]["action"]
                        reward = self._calculate_reward(pnl)
                        
                        self.agent.remember(prev_state, prev_action, reward, state, True)
                        self.agent.replay()
                    
                    # Open new BUY position
                    self._open_position(symbol, "BUY", current_price, bars, state, action)
            
            elif action_str == "SELL":
                if not position:
                    # Open new SELL position
                    self._open_position(symbol, "SELL", current_price, bars, state, action)
                elif position.side == "BUY":
                    # Close BUY position
                    pnl = self.broker.close_position(symbol, current_price, "Agent Signal")
                    
                    # RL: Record transition
                    if symbol in self.prev_states:
                        prev_state = self.prev_states[symbol]["state"]
                        prev_action = self.prev_states[symbol]["action"]
                        reward = self._calculate_reward(pnl)
                        
                        self.agent.remember(prev_state, prev_action, reward, state, True)
                        self.agent.replay()
                    
                    # Open new SELL position
                    self._open_position(symbol, "SELL", current_price, bars, state, action)
            
            # Store state for next iteration (if we have a position)
            if self.broker.get_position(symbol):
                self.prev_states[symbol] = {
                    "state": state,
                    "action": action
                }
        
        except Exception as e:
            print(f"❌ Error processing {symbol}: {e}")
    
    def _open_position(self, symbol: str, side: str, current_price: float, 
                      bars: List, state, action: int):
        """Open a new position"""
        # Calculate SL/TP
        stop_loss, take_profit = risk.calculate_sl_tp(current_price, side)
        
        # Calculate position size
        equity = self.broker.get_equity()
        size = risk.position_size(equity, current_price, stop_loss)
        
        # Place order
        success = self.broker.open_position(
            symbol, side, size, current_price, stop_loss, take_profit
        )
        
        if success:
            # Store state for RL
            self.prev_states[symbol] = {
                "state": state,
                "action": action
            }
    
    def _calculate_reward(self, pnl: Optional[float]) -> float:
        """
        Calculate reward for RL agent.
        Uses sign of PnL or scaled PnL.
        """
        if pnl is None:
            return 0.0
        
        # Simple: sign of PnL
        if pnl > 0:
            return 1.0
        elif pnl < 0:
            return -1.0
        else:
            return 0.0
        
        # Alternative: scaled PnL
        # return np.tanh(pnl / 100.0)  # Normalize around 100 units
    
    def save_agent(self):
        """Save the RL agent"""
        self.agent.save()
    
    def load_agent(self):
        """Load the RL agent"""
        self.agent.load()


def run_trading_loop(engine: TradingEngine, symbols: List[str], running_flag):
    """
    Main trading loop that cycles through symbols.
    
    Args:
        engine: TradingEngine instance
        symbols: List of symbols to trade
        running_flag: Dictionary with 'value' key to control loop
    """
    print(f"🔄 Trading loop started with {len(symbols)} symbols")
    
    # Try to load existing agent
    engine.load_agent()
    
    while running_flag.get("value", False):
        try:
            for symbol in symbols:
                if not running_flag.get("value", False):
                    break
                
                # Update latest data
                data.update_latest_bar(symbol)
                
                # Process symbol
                engine.process_symbol(symbol)
                
                # Rate limiting
                time.sleep(0.3)
            
            # Brief pause between cycles
            time.sleep(1.0)
        
        except KeyboardInterrupt:
            print("\n⚠️  Keyboard interrupt received")
            break
        except Exception as e:
            print(f"❌ Error in trading loop: {e}")
            time.sleep(5.0)
    
    # Save agent on stop
    print("💾 Saving agent...")
    engine.save_agent()
    
    print("🛑 Trading loop stopped")
