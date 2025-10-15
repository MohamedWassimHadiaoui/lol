"""Trading engine that orchestrates all components."""

import time
import logging
from typing import Dict, List, Optional
import os

logger = logging.getLogger(__name__)

class TradingEngine:
    """Main trading engine that coordinates all components."""
    
    def __init__(self, config, data_manager, strategies, risk_manager, broker, agent):
        self.config = config
        self.data_manager = data_manager
        self.strategies = strategies
        self.risk_manager = risk_manager
        self.broker = broker
        self.agent = agent
        
        # Trading state
        self.running = False
        self.symbols = []
        self.last_prices = {}  # symbol -> last_price for reward calculation
        
        # Performance tracking
        self.total_trades = 0
        self.winning_trades = 0
        self.total_pnl = 0.0
        
        logger.info("Trading Engine initialized")
    
    def initialize(self, symbols: List[str]):
        """Initialize the engine with symbols to trade."""
        self.symbols = symbols
        self.data_manager.update_symbols(symbols)
        
        # Prime data for all symbols
        logger.info(f"Priming data for {len(symbols)} symbols...")
        for symbol in symbols:
            bars = self.data_manager.fetch_ohlcv(symbol)
            if bars:
                self.last_prices[symbol] = bars[-1][4]  # Last close price
                logger.info(f"Primed {symbol}: {len(bars)} bars")
            else:
                logger.warning(f"Failed to prime data for {symbol}")
        
        logger.info("Engine initialization complete")
    
    def start(self):
        """Start the trading engine."""
        if self.running:
            logger.warning("Trading engine is already running")
            return
        
        self.running = True
        logger.info("Trading engine started")
    
    def stop(self):
        """Stop the trading engine."""
        self.running = False
        logger.info("Trading engine stopped")
    
    def is_running(self) -> bool:
        """Check if engine is running."""
        return self.running
    
    def tick(self):
        """Process one trading tick for all symbols."""
        if not self.running:
            return
        
        for symbol in self.symbols:
            try:
                self._process_symbol(symbol)
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
    
    def _process_symbol(self, symbol: str):
        """Process trading logic for a single symbol."""
        # Fetch latest data
        bars = self.data_manager.fetch_ohlcv(symbol)
        if not bars or len(bars) < 20:  # Need minimum bars for strategies
            return
        
        current_price = bars[-1][4]  # Latest close price
        previous_price = self.last_prices.get(symbol, current_price)
        
        # Update position management for existing positions
        self._update_positions(symbol, current_price)
        
        # Generate strategy signals
        strategy_signals = self.strategies.get_signals(symbol, bars)
        
        # Build state vector for RL agent
        state = self.agent.get_state_vector(symbol, self.data_manager, self.strategies, self.broker)
        
        # Get agent action
        action = self.agent.act(state)
        
        # Execute action
        self._execute_action(symbol, action, current_price, strategy_signals)
        
        # Calculate reward and train agent
        reward = self.agent.calculate_reward(symbol, self.broker, current_price, previous_price)
        next_state = self.agent.get_state_vector(symbol, self.data_manager, self.strategies, self.broker)
        
        # Store experience and train
        self.agent.remember(state, action, reward, next_state, False)
        self.agent.replay()
        
        # Update last price
        self.last_prices[symbol] = current_price
    
    def _update_positions(self, symbol: str, current_price: float):
        """Update existing positions (check SL/TP, trailing stops)."""
        position = self.broker.get_position(symbol)
        if not position:
            return
        
        # Check stop loss
        if self.risk_manager.check_stop_loss(position, current_price):
            logger.info(f"Stop loss triggered for {symbol} @ {current_price:.4f}")
            self.broker.close_position(symbol, current_price)
            self._update_trade_stats(position, current_price)
            return
        
        # Check take profit
        if self.risk_manager.check_take_profit(position, current_price):
            logger.info(f"Take profit triggered for {symbol} @ {current_price:.4f}")
            self.broker.close_position(symbol, current_price)
            self._update_trade_stats(position, current_price)
            return
        
        # Update trailing stop
        if self.config.TRAILING_STOP:
            new_stop = self.risk_manager.update_trailing_stop(position, current_price)
            if new_stop is not None:
                self.broker.update_position(symbol, stop_loss=new_stop)
    
    def _execute_action(self, symbol: str, action: int, current_price: float, 
                       strategy_signals: Dict[str, Optional[str]]):
        """Execute agent action."""
        # Action mapping: 0=HOLD, 1=BUY, 2=SELL
        if action == 0:  # HOLD
            return
        
        # Check if we already have a position
        existing_position = self.broker.get_position(symbol)
        
        if action == 1:  # BUY
            if existing_position and existing_position['side'] == "SELL":
                # Close short position first
                self.broker.close_position(symbol, current_price)
                self._update_trade_stats(existing_position, current_price)
            
            if not existing_position or existing_position['side'] != "BUY":
                # Open long position
                self._open_position(symbol, "BUY", current_price)
        
        elif action == 2:  # SELL
            if existing_position and existing_position['side'] == "BUY":
                # Close long position first
                self.broker.close_position(symbol, current_price)
                self._update_trade_stats(existing_position, current_price)
            
            if not existing_position or existing_position['side'] != "SELL":
                # Open short position
                self._open_position(symbol, "SELL", current_price)
    
    def _open_position(self, symbol: str, side: str, current_price: float):
        """Open a new position with risk management."""
        try:
            # Calculate position size
            equity = self.broker.get_equity()
            stop_loss = self.risk_manager.calculate_stop_loss(current_price, side)
            size = self.risk_manager.calculate_position_size(equity, current_price, stop_loss, side)
            
            if size <= 0:
                logger.warning(f"Invalid position size for {symbol}: {size}")
                return
            
            # Place order
            success = self.broker.place_order(symbol, side, size, current_price)
            if not success:
                logger.error(f"Failed to place order for {symbol}")
                return
            
            # Set stop loss and take profit
            take_profit = self.risk_manager.calculate_take_profit(current_price, side)
            self.broker.update_position(symbol, stop_loss=stop_loss, take_profit=take_profit)
            
            logger.info(f"Opened {side} position: {size} {symbol} @ {current_price:.4f}")
            
        except Exception as e:
            logger.error(f"Error opening position for {symbol}: {e}")
    
    def _update_trade_stats(self, position: Dict, exit_price: float):
        """Update trade statistics."""
        try:
            entry_price = position['entry_price']
            size = position['size']
            side = position['side']
            
            # Calculate PnL
            pnl = self.risk_manager.calculate_realized_pnl(entry_price, exit_price, size, side)
            self.total_pnl += pnl
            
            # Update trade counts
            self.total_trades += 1
            if pnl > 0:
                self.winning_trades += 1
            
            logger.info(f"Trade closed: {side} {size} {position['symbol']} "
                       f"Entry: {entry_price:.4f} Exit: {exit_price:.4f} PnL: {pnl:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating trade stats: {e}")
    
    def get_performance_stats(self) -> Dict:
        """Get performance statistics."""
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        return {
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'win_rate': win_rate,
            'total_pnl': self.total_pnl,
            'equity': self.broker.get_equity(),
            'initial_equity': self.broker.initial_equity,
            'return_pct': ((self.broker.get_equity() / self.broker.initial_equity) - 1) * 100
        }
    
    def get_positions_summary(self) -> Dict[str, Dict]:
        """Get summary of all current positions."""
        positions = {}
        for symbol in self.symbols:
            position = self.broker.get_position(symbol)
            if position:
                current_price = self.data_manager.get_price(symbol)
                if current_price:
                    unrealized_pnl = self.risk_manager.calculate_pnl(position, current_price)
                    positions[symbol] = {
                        'side': position['side'],
                        'size': position['size'],
                        'entry_price': position['entry_price'],
                        'current_price': current_price,
                        'unrealized_pnl': unrealized_pnl,
                        'stop_loss': position.get('stop_loss', 0),
                        'take_profit': position.get('take_profit', 0)
                    }
        return positions
    
    def save_agent_model(self, filepath: str = "./models/dqn.pth"):
        """Save the RL agent model."""
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            self.agent.save(filepath)
        except Exception as e:
            logger.error(f"Error saving agent model: {e}")
    
    def load_agent_model(self, filepath: str = "./models/dqn.pth"):
        """Load the RL agent model."""
        try:
            if os.path.exists(filepath):
                self.agent.load(filepath)
            else:
                logger.info(f"Model file not found: {filepath}")
        except Exception as e:
            logger.error(f"Error loading agent model: {e}")