"""
Main Trading Bot
Orchestrates all components for autonomous trading
"""

import time
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from .api.kucoin_client import KuCoinFuturesClient
from .analysis.technical_indicators import TechnicalIndicators
from .strategies.scalping import ScalpingStrategy
from .strategies.breakout import BreakoutStrategy
from .strategies.momentum_reversal import MomentumReversalStrategy
from .strategies.fibonacci_retracement import FibonacciRetracementStrategy
from .rl.dqn_agent import DQNAgent
from .risk.risk_manager import RiskManager
from .execution.execution_engine import ExecutionEngine
from .utils.logger import get_logger
from .utils.config_loader import get_config


class TradingBot:
    """Main AI-powered trading bot"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize trading bot
        
        Args:
            config_path: Path to configuration file
        """
        # Load configuration
        self.config = get_config(config_path)
        self.logger = get_logger(
            log_level=self.config.get('logging.level', 'INFO'),
            log_file=self.config.get('logging.log_file')
        )
        
        self.logger.info("=" * 80)
        self.logger.info("KuCoin Futures AI Trading Bot Starting...")
        self.logger.info("=" * 80)
        
        # Initialize API client
        self.api_client = KuCoinFuturesClient(
            api_key=self.config.get('api.api_key'),
            api_secret=self.config.get('api.api_secret'),
            api_passphrase=self.config.get('api.api_passphrase'),
            sandbox=self.config.get('api.sandbox', True)
        )
        
        # Initialize risk manager
        self.risk_manager = RiskManager(self.config.get('risk', {}))
        
        # Initialize execution engine
        self.execution_engine = ExecutionEngine(
            self.api_client,
            self.risk_manager,
            self.config.get('trading', {})
        )
        
        # Initialize strategies
        self.strategies = self._initialize_strategies()
        
        # Initialize RL agent
        self.rl_enabled = self.config.get('rl.enabled', True)
        self.rl_agent = None
        
        if self.rl_enabled:
            state_size = 15  # Size of state vector
            self.rl_agent = DQNAgent(state_size, self.config.get('rl', {}))
            
            # Try to load existing model
            model_path = "models/dqn_model.h5"
            self.rl_agent.load(model_path)
        
        # Bot state
        self.running = False
        self.symbol = self.config.get('trading.symbol', 'XBTUSDTM')
        self.timeframe = self.config.get('trading.timeframe', '1m')
        self.update_interval = 60  # Update every 60 seconds
        
        # Performance tracking
        self.total_trades = 0
        self.episode = 0
        
        self.logger.info("Trading Bot initialized successfully")
    
    def _initialize_strategies(self) -> Dict[str, Any]:
        """
        Initialize trading strategies
        
        Returns:
            Dictionary of strategies
        """
        strategies = {}
        enabled_strategies = self.config.get('strategies.enabled', [])
        
        if 'scalping' in enabled_strategies:
            strategies['scalping'] = ScalpingStrategy(
                self.config.get('strategies.scalping', {})
            )
        
        if 'breakout' in enabled_strategies:
            strategies['breakout'] = BreakoutStrategy(
                self.config.get('strategies.breakout', {})
            )
        
        if 'momentum_reversal' in enabled_strategies:
            strategies['momentum_reversal'] = MomentumReversalStrategy(
                self.config.get('strategies.momentum_reversal', {})
            )
        
        if 'fibonacci_retracement' in enabled_strategies:
            strategies['fibonacci_retracement'] = FibonacciRetracementStrategy(
                self.config.get('strategies.fibonacci_retracement', {})
            )
        
        self.logger.info(f"Initialized {len(strategies)} strategies: {list(strategies.keys())}")
        
        return strategies
    
    def fetch_market_data(self) -> Optional[pd.DataFrame]:
        """
        Fetch and prepare market data
        
        Returns:
            DataFrame with OHLCV and indicators
        """
        try:
            # Fetch recent klines (last 200 candles)
            granularity = 1  # 1 minute
            to_time = int(time.time() * 1000)
            from_time = to_time - (200 * 60 * 1000)  # 200 minutes ago
            
            df = self.api_client.get_klines(
                symbol=self.symbol,
                granularity=granularity,
                from_time=from_time,
                to_time=to_time
            )
            
            if df.empty:
                self.logger.warning("No market data received")
                return None
            
            # Add technical indicators
            indicators_config = self.config.get('indicators', {})
            df = TechnicalIndicators.add_all_indicators(df, indicators_config)
            
            return df
        
        except Exception as e:
            self.logger.error(f"Failed to fetch market data: {e}")
            return None
    
    def select_best_strategy(self, data: pd.DataFrame) -> Optional[Dict[str, Any]]:
        """
        Analyze all strategies and select the best signal
        
        Args:
            data: Market data with indicators
            
        Returns:
            Best trading signal or None
        """
        signals = []
        
        # Get signals from all strategies
        for name, strategy in self.strategies.items():
            signal = strategy.analyze(data)
            
            if signal['action'] != 'hold' and signal['confidence'] > 0:
                signal['strategy'] = name
                signals.append(signal)
                
                self.logger.strategy(
                    f"{name}: {signal['action'].upper()} @ {signal['entry_price']:.2f} "
                    f"(Confidence: {signal['confidence']:.2f})"
                )
        
        # Select signal with highest confidence
        if not signals:
            return None
        
        best_signal = max(signals, key=lambda x: x['confidence'])
        
        self.logger.strategy(
            f"Selected strategy: {best_signal['strategy']} "
            f"({best_signal['confidence']:.2f} confidence)"
        )
        
        return best_signal
    
    def get_rl_action(self, state: np.ndarray) -> int:
        """
        Get action from RL agent
        
        Args:
            state: Current state
            
        Returns:
            Action (0=hold, 1=buy, 2=sell)
        """
        if not self.rl_enabled or not self.rl_agent:
            return DQNAgent.ACTION_HOLD
        
        action = self.rl_agent.get_action(state, training=True)
        
        return action
    
    def combine_strategy_and_rl(
        self,
        strategy_signal: Optional[Dict[str, Any]],
        rl_action: int,
        current_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Combine traditional strategy signal with RL action
        
        Args:
            strategy_signal: Signal from traditional strategy
            rl_action: Action from RL agent
            current_data: Current market data
            
        Returns:
            Combined trading signal
        """
        # If RL says hold, respect it
        if rl_action == DQNAgent.ACTION_HOLD:
            self.logger.rl("RL Agent: HOLD - Overriding strategy signal")
            return None
        
        # If no strategy signal, check if RL wants to trade
        if not strategy_signal:
            # RL can initiate trades if confident
            if rl_action != DQNAgent.ACTION_HOLD:
                current_price = current_data.get('close', 0)
                
                if rl_action == DQNAgent.ACTION_BUY:
                    action = 'buy'
                    stop_loss = current_price * 0.99
                    take_profit = current_price * 1.02
                else:
                    action = 'sell'
                    stop_loss = current_price * 1.01
                    take_profit = current_price * 0.98
                
                self.logger.rl(f"RL Agent initiating {action.upper()} trade")
                
                return {
                    'action': action,
                    'confidence': 0.6,
                    'entry_price': current_price,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'reason': 'RL-initiated trade',
                    'strategy': 'RL'
                }
            
            return None
        
        # If strategy and RL agree, boost confidence
        strategy_action = strategy_signal['action']
        
        if (strategy_action == 'buy' and rl_action == DQNAgent.ACTION_BUY) or \
           (strategy_action == 'sell' and rl_action == DQNAgent.ACTION_SELL):
            
            # Boost confidence
            strategy_signal['confidence'] = min(strategy_signal['confidence'] * 1.2, 0.95)
            self.logger.rl(f"RL Agent agrees with strategy - Confidence boosted to {strategy_signal['confidence']:.2f}")
            
            return strategy_signal
        
        # If they disagree, reduce confidence
        else:
            strategy_signal['confidence'] *= 0.7
            self.logger.rl(f"RL Agent disagrees - Confidence reduced to {strategy_signal['confidence']:.2f}")
            
            # If confidence too low, skip trade
            if strategy_signal['confidence'] < 0.5:
                return None
            
            return strategy_signal
    
    def trading_loop_iteration(self) -> None:
        """Execute one iteration of the trading loop"""
        try:
            # Fetch market data
            data = self.fetch_market_data()
            
            if data is None or len(data) < 50:
                self.logger.warning("Insufficient market data")
                return
            
            # Get current price and account info
            current_row = data.iloc[-1]
            current_price = current_row['close']
            
            account_info = self.api_client.get_account_overview()
            account_balance = float(account_info.get('availableBalance', 0))
            
            self.logger.info(f"Current Price: {current_price:.2f} | Balance: ${account_balance:.2f}")
            
            # Update existing positions
            self.execution_engine.update_positions(current_price)
            
            # Get performance stats
            stats = self.execution_engine.get_performance_stats()
            self.logger.info(
                f"Performance: {stats['total_trades']} trades | "
                f"Win Rate: {stats['win_rate']:.1f}% | "
                f"Total PnL: ${stats['total_pnl']:.2f}"
            )
            
            # Prepare state for RL
            position_info = {
                'is_open': self.execution_engine.get_open_position_count() > 0,
                'side': 0,
                'unrealized_pnl': self.execution_engine.get_unrealized_pnl(current_price)
            }
            
            current_data = current_row.to_dict()
            
            # Get strategy signal
            strategy_signal = self.select_best_strategy(data)
            
            # Get RL action
            rl_action = DQNAgent.ACTION_HOLD
            state = None
            
            if self.rl_enabled and self.rl_agent:
                state = self.rl_agent.get_state_from_data(current_data, position_info)
                rl_action = self.get_rl_action(state)
            
            # Combine strategy and RL
            final_signal = self.combine_strategy_and_rl(strategy_signal, rl_action, current_data)
            
            # Execute signal if valid
            if final_signal and final_signal['action'] != 'hold':
                position = self.execution_engine.execute_signal(final_signal, account_balance)
                
                if position:
                    self.total_trades += 1
            
            # Train RL agent
            if self.rl_enabled and self.rl_agent and state is not None:
                # Calculate reward based on recent performance
                reward = 0.0
                
                if len(self.execution_engine.closed_positions) > 0:
                    last_trade = self.execution_engine.closed_positions[-1]
                    reward = self.rl_agent.calculate_reward(
                        rl_action,
                        last_trade.entry_price,
                        last_trade.exit_price or current_price,
                        False,
                        last_trade.pnl
                    )
                
                # Get next state
                next_state = self.rl_agent.get_state_from_data(current_data, position_info)
                
                # Remember experience
                self.rl_agent.remember(state, rl_action, reward, next_state, False)
                
                # Train periodically
                if self.total_trades % self.rl_agent.training_freq == 0:
                    loss = self.rl_agent.train()
                    if loss:
                        self.logger.rl(f"Training loss: {loss:.4f} | Epsilon: {self.rl_agent.epsilon:.4f}")
            
            # Save model periodically
            if self.rl_enabled and self.rl_agent and self.total_trades % 100 == 0 and self.total_trades > 0:
                self.rl_agent.save("models/dqn_model.h5")
        
        except Exception as e:
            self.logger.error(f"Error in trading loop: {e}", exc_info=True)
    
    def run(self) -> None:
        """Run the trading bot"""
        self.running = True
        self.logger.info("Trading bot started")
        
        try:
            while self.running:
                self.trading_loop_iteration()
                
                # Sleep until next update
                time.sleep(self.update_interval)
        
        except KeyboardInterrupt:
            self.logger.info("Shutdown signal received")
        
        except Exception as e:
            self.logger.error(f"Fatal error: {e}", exc_info=True)
        
        finally:
            self.stop()
    
    def stop(self) -> None:
        """Stop the trading bot"""
        self.logger.info("Stopping trading bot...")
        self.running = False
        
        # Close all open positions
        if self.execution_engine.get_open_position_count() > 0:
            ticker = self.api_client.get_ticker(self.symbol)
            current_price = float(ticker.get('price', 0)) if ticker else 0
            
            if current_price > 0:
                self.execution_engine.close_all_positions(current_price, "Bot shutdown")
        
        # Save RL model
        if self.rl_enabled and self.rl_agent:
            self.rl_agent.save("models/dqn_model.h5")
        
        # Print final stats
        stats = self.execution_engine.get_performance_stats()
        
        self.logger.info("=" * 80)
        self.logger.info("Final Performance Summary:")
        self.logger.info(f"  Total Trades: {stats['total_trades']}")
        self.logger.info(f"  Winning Trades: {stats['winning_trades']}")
        self.logger.info(f"  Losing Trades: {stats['losing_trades']}")
        self.logger.info(f"  Win Rate: {stats['win_rate']:.2f}%")
        self.logger.info(f"  Total PnL: ${stats['total_pnl']:.2f}")
        self.logger.info(f"  Average PnL: ${stats['average_pnl']:.2f}")
        self.logger.info(f"  Best Trade: ${stats['best_trade']:.2f}")
        self.logger.info(f"  Worst Trade: ${stats['worst_trade']:.2f}")
        self.logger.info("=" * 80)
        self.logger.info("Trading bot stopped successfully")


def main():
    """Main entry point"""
    bot = TradingBot()
    bot.run()


if __name__ == "__main__":
    main()
