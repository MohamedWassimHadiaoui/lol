"""
Trade execution engine for real-time trading
"""
import asyncio
import uuid
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from loguru import logger
import pandas as pd

from ..api.kucoin_client import KuCoinFuturesClient
from ..strategies.base_strategy import TradingSignal, SignalType
from ..strategies.strategy_manager import StrategyManager
from ..risk.risk_manager import RiskManager
from ..utils.technical_indicators import TechnicalIndicators, MarketConditionAnalyzer
from ..ml.dqn_agent import DQNAgent
from ..config.settings import settings


class TradeExecutor:
    """
    Real-time trade execution engine
    
    This class coordinates all components to make trading decisions and execute trades
    in real-time based on market data, strategy signals, and risk management rules.
    """
    
    def __init__(self, initial_balance: float = None):
        # Initialize components
        self.kucoin_client = KuCoinFuturesClient()
        self.strategy_manager = StrategyManager()
        self.risk_manager = RiskManager(initial_balance or settings.trading.initial_balance)
        
        # ML agent (optional)
        self.ml_agent = None
        self.use_ml_agent = False
        
        # Execution state
        self.is_running = False
        self.last_data_update = None
        self.current_market_data = None
        self.current_indicators = None
        
        # Performance tracking
        self.execution_history = []
        self.active_orders = {}
        self.position_tracker = {}
        
        # Execution parameters
        self.data_update_interval = 60  # seconds
        self.execution_interval = 30   # seconds
        self.max_retries = 3
        
        logger.info("Trade Executor initialized")
    
    async def initialize(self):
        """Initialize the trade executor"""
        try:
            # Test API connection
            if not self.kucoin_client.is_connected:
                logger.error("KuCoin API connection failed")
                return False
            
            # Get initial balance
            balance_info = await self.kucoin_client.get_balance()
            if balance_info['total'] > 0:
                self.risk_manager.current_balance = balance_info['total']
                logger.info(f"Current balance: ${balance_info['total']:,.2f}")
            
            # Load ML model if available
            await self._load_ml_model()
            
            logger.info("Trade Executor initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing Trade Executor: {e}")
            return False
    
    async def start_trading(self):
        """Start the main trading loop"""
        try:
            if not await self.initialize():
                logger.error("Failed to initialize Trade Executor")
                return
            
            self.is_running = True
            logger.info("Starting real-time trading...")
            
            # Main trading loop
            while self.is_running:
                try:
                    # Update market data
                    await self._update_market_data()
                    
                    # Process existing positions
                    await self._process_existing_positions()
                    
                    # Generate and execute new signals
                    await self._process_new_signals()
                    
                    # Update risk metrics
                    self._update_risk_metrics()
                    
                    # Wait for next iteration
                    await asyncio.sleep(self.execution_interval)
                    
                except Exception as e:
                    logger.error(f"Error in trading loop: {e}")
                    await asyncio.sleep(5)  # Short pause before retrying
            
        except Exception as e:
            logger.error(f"Critical error in trading loop: {e}")
        finally:
            await self.stop_trading()
    
    async def stop_trading(self):
        """Stop trading and cleanup"""
        try:
            self.is_running = False
            
            # Cancel all open orders
            await self._cancel_all_orders()
            
            # Close all positions if emergency stop
            if self.risk_manager.emergency_stop_active:
                await self._emergency_close_positions()
            
            logger.info("Trading stopped")
            
        except Exception as e:
            logger.error(f"Error stopping trading: {e}")
    
    async def _update_market_data(self):
        """Update market data and technical indicators"""
        try:
            # Fetch latest market data
            market_data = await self.kucoin_client.get_market_data(timeframe='1m', limit=100)
            
            if market_data.empty:
                logger.warning("No market data received")
                return
            
            self.current_market_data = market_data
            self.last_data_update = datetime.now()
            
            # Calculate technical indicators
            self.current_indicators = TechnicalIndicators.calculate_all_indicators(market_data)
            
            logger.debug("Market data and indicators updated")
            
        except Exception as e:
            logger.error(f"Error updating market data: {e}")
    
    async def _process_existing_positions(self):
        """Process existing positions for stop-loss and take-profit"""
        try:
            if not self.current_market_data or self.current_market_data.empty:
                return
            
            current_price = self.current_market_data['close'].iloc[-1]
            current_prices = {settings.trading.symbol: current_price}
            
            # Check stop-loss and take-profit
            positions_to_close = self.risk_manager.check_stop_loss_take_profit(current_prices)
            
            for position_info in positions_to_close:
                await self._close_position(
                    position_info['position_id'],
                    position_info['current_price'],
                    position_info['reason']
                )
            
            # Update trailing stops
            self.risk_manager.update_trailing_stops(current_prices)
            
            # Update unrealized PnL for open positions
            await self._update_position_pnl(current_price)
            
        except Exception as e:
            logger.error(f"Error processing existing positions: {e}")
    
    async def _process_new_signals(self):
        """Generate and process new trading signals"""
        try:
            if not self.current_market_data or not self.current_indicators:
                return
            
            # Get market condition
            market_condition = MarketConditionAnalyzer.get_market_condition(self.current_indicators)
            
            # Get strategy signal
            strategy_signal = self.strategy_manager.get_trading_signal(
                self.current_market_data, self.current_indicators
            )
            
            # Get ML signal if available
            ml_signal = None
            if self.use_ml_agent and self.ml_agent:
                ml_signal = await self._get_ml_signal()
            
            # Combine signals
            final_signal = self._combine_signals(strategy_signal, ml_signal)
            
            if final_signal and final_signal.signal_type != SignalType.HOLD:
                await self._execute_signal(final_signal, market_condition)
            
        except Exception as e:
            logger.error(f"Error processing new signals: {e}")
    
    def _combine_signals(self, strategy_signal: TradingSignal, 
                        ml_signal: Optional[TradingSignal]) -> TradingSignal:
        """Combine strategy and ML signals"""
        try:
            if not ml_signal or not self.use_ml_agent:
                return strategy_signal
            
            # If both signals agree, boost confidence
            if strategy_signal.signal_type == ml_signal.signal_type:
                combined_confidence = min(
                    (strategy_signal.confidence + ml_signal.confidence) / 2 * 1.2, 1.0
                )
                
                strategy_signal.confidence = combined_confidence
                strategy_signal.metadata['ml_confirmation'] = True
                strategy_signal.metadata['ml_confidence'] = ml_signal.confidence
                
                return strategy_signal
            
            # If signals disagree, reduce confidence or hold
            elif (strategy_signal.signal_type != SignalType.HOLD and 
                  ml_signal.signal_type != SignalType.HOLD):
                
                # Use the signal with higher confidence but reduce it
                if strategy_signal.confidence > ml_signal.confidence:
                    strategy_signal.confidence *= 0.6
                    strategy_signal.metadata['ml_disagreement'] = True
                    return strategy_signal
                else:
                    ml_signal.confidence *= 0.6
                    ml_signal.metadata['strategy_disagreement'] = True
                    return ml_signal
            
            # If one is HOLD, use the other with reduced confidence
            elif strategy_signal.signal_type == SignalType.HOLD:
                ml_signal.confidence *= 0.8
                return ml_signal
            else:
                strategy_signal.confidence *= 0.8
                return strategy_signal
                
        except Exception as e:
            logger.error(f"Error combining signals: {e}")
            return strategy_signal
    
    async def _execute_signal(self, signal: TradingSignal, market_condition: Dict):
        """Execute a trading signal"""
        try:
            current_price = self.current_market_data['close'].iloc[-1]
            
            # Calculate position size
            atr = self.current_indicators.get('atr', pd.Series())
            current_atr = atr.iloc[-1] if not atr.empty else None
            
            position_info = self.risk_manager.calculate_position_size(
                signal, current_price, self.risk_manager.current_balance, current_atr
            )
            
            if position_info['position_size'] <= 0:
                logger.debug("Position size too small or risk limits exceeded")
                return
            
            # Validate trade
            validation = self.risk_manager.validate_trade(
                signal, position_info['position_size'], current_price
            )
            
            if not validation['approved']:
                logger.warning(f"Trade rejected: {', '.join(validation['reasons'])}")
                return
            
            # Execute the trade
            success = await self._place_order(signal, position_info, current_price)
            
            if success:
                # Update strategy performance
                strategy_name = signal.metadata.get('selected_strategy') or signal.metadata.get('strategy')
                if strategy_name:
                    # We'll update performance when the trade is closed
                    pass
                
                logger.info(f"Trade executed: {signal.signal_type.value} "
                           f"{position_info['position_size']:.4f} @ {current_price:.2f}")
            
        except Exception as e:
            logger.error(f"Error executing signal: {e}")
    
    async def _place_order(self, signal: TradingSignal, position_info: Dict, 
                          current_price: float) -> bool:
        """Place order with KuCoin"""
        try:
            position_size = position_info['position_size']
            
            # Place market order
            if signal.signal_type == SignalType.BUY:
                order = await self.kucoin_client.place_market_order('buy', position_size)
            else:  # SELL
                order = await self.kucoin_client.place_market_order('sell', position_size)
            
            if not order or 'id' not in order:
                logger.error("Failed to place order")
                return False
            
            # Generate position ID
            position_id = str(uuid.uuid4())
            
            # Track the order
            self.active_orders[order['id']] = {
                'position_id': position_id,
                'signal': signal,
                'position_info': position_info,
                'order_time': datetime.now()
            }
            
            # Place stop-loss order if specified
            if signal.stop_loss:
                stop_side = 'sell' if signal.signal_type == SignalType.BUY else 'buy'
                stop_order = await self.kucoin_client.place_stop_order(
                    stop_side, position_size, signal.stop_loss, reduce_only=True
                )
                
                if stop_order and 'id' in stop_order:
                    self.active_orders[stop_order['id']] = {
                        'position_id': position_id,
                        'order_type': 'stop_loss',
                        'parent_order': order['id']
                    }
            
            # Place take-profit order if specified
            if signal.take_profit:
                tp_side = 'sell' if signal.signal_type == SignalType.BUY else 'buy'
                tp_order = await self.kucoin_client.place_limit_order(
                    tp_side, position_size, signal.take_profit, reduce_only=True
                )
                
                if tp_order and 'id' in tp_order:
                    self.active_orders[tp_order['id']] = {
                        'position_id': position_id,
                        'order_type': 'take_profit',
                        'parent_order': order['id']
                    }
            
            # Update risk manager
            self.risk_manager.update_position(
                position_id, current_price, position_size, signal, current_price
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return False
    
    async def _close_position(self, position_id: str, exit_price: float, reason: str):
        """Close a position"""
        try:
            # Close position in risk manager
            trade_result = self.risk_manager.close_position(position_id, exit_price)
            
            if trade_result:
                # Update strategy performance
                if 'strategy' in trade_result:
                    strategy_name = trade_result['strategy']
                    return_pct = trade_result.get('return_percentage', 0)
                    self.strategy_manager.update_strategy_performance(strategy_name, return_pct)
                
                # Record execution
                self.execution_history.append({
                    'timestamp': datetime.now(),
                    'position_id': position_id,
                    'action': 'close',
                    'reason': reason,
                    'exit_price': exit_price,
                    'pnl': trade_result.get('pnl', 0),
                    'return_percentage': trade_result.get('return_percentage', 0)
                })
                
                logger.info(f"Position {position_id} closed: {reason}, "
                           f"PnL: ${trade_result.get('pnl', 0):.2f}")
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
    
    async def _update_position_pnl(self, current_price: float):
        """Update unrealized PnL for open positions"""
        try:
            for position_id, position in self.risk_manager.current_positions.items():
                unrealized_pnl = self.risk_manager._calculate_unrealized_pnl(
                    position['entry_price'], current_price,
                    position['position_size'], position['signal_type']
                )
                position['unrealized_pnl'] = unrealized_pnl
                
        except Exception as e:
            logger.error(f"Error updating position PnL: {e}")
    
    async def _cancel_all_orders(self):
        """Cancel all open orders"""
        try:
            success = await self.kucoin_client.cancel_all_orders()
            if success:
                self.active_orders.clear()
                logger.info("All orders cancelled")
            
        except Exception as e:
            logger.error(f"Error cancelling orders: {e}")
    
    async def _emergency_close_positions(self):
        """Emergency close all positions"""
        try:
            success = await self.kucoin_client.close_position()
            if success:
                self.risk_manager.force_close_all_positions()
                logger.critical("Emergency position closure executed")
            
        except Exception as e:
            logger.error(f"Error in emergency close: {e}")
    
    async def _load_ml_model(self):
        """Load ML model if available"""
        try:
            import os
            model_path = os.path.join(settings.ml.model_save_path, "dqn_model_best")
            
            if os.path.exists(f"{model_path}_main.h5"):
                # Initialize agent with correct state size
                # This would need to be determined from the saved model
                state_size = 113  # From our environment
                self.ml_agent = DQNAgent(state_size)
                self.ml_agent.load_model(model_path)
                self.use_ml_agent = True
                logger.info("ML model loaded successfully")
            else:
                logger.info("No ML model found, using strategies only")
                
        except Exception as e:
            logger.warning(f"Could not load ML model: {e}")
            self.use_ml_agent = False
    
    async def _get_ml_signal(self) -> Optional[TradingSignal]:
        """Get signal from ML agent"""
        try:
            if not self.ml_agent or not self.current_market_data or not self.current_indicators:
                return None
            
            # Prepare state (this would need to match the training environment)
            # For now, return None as we'd need to implement state preparation
            # that matches the training environment exactly
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting ML signal: {e}")
            return None
    
    def _update_risk_metrics(self):
        """Update risk metrics and check limits"""
        try:
            # Reset daily limits if needed
            self.risk_manager.reset_daily_limits()
            
            # Get current risk metrics
            risk_metrics = self.risk_manager.get_risk_metrics()
            
            # Log important metrics periodically
            if datetime.now().minute % 15 == 0:  # Every 15 minutes
                logger.info(f"Risk Metrics - Balance: ${risk_metrics['current_balance']:,.2f}, "
                           f"Drawdown: {risk_metrics['current_drawdown']:.2%}, "
                           f"Open Positions: {risk_metrics['open_positions']}, "
                           f"Win Rate: {risk_metrics['win_rate']:.2%}")
            
        except Exception as e:
            logger.error(f"Error updating risk metrics: {e}")
    
    def get_status(self) -> Dict:
        """Get current executor status"""
        try:
            risk_metrics = self.risk_manager.get_risk_metrics()
            strategy_info = self.strategy_manager.get_strategy_info()
            
            return {
                'is_running': self.is_running,
                'last_data_update': self.last_data_update,
                'current_price': self.current_market_data['close'].iloc[-1] if self.current_market_data is not None and not self.current_market_data.empty else None,
                'risk_metrics': risk_metrics,
                'strategy_info': strategy_info,
                'active_orders': len(self.active_orders),
                'execution_history_count': len(self.execution_history),
                'ml_agent_active': self.use_ml_agent
            }
            
        except Exception as e:
            logger.error(f"Error getting status: {e}")
            return {'error': str(e)}
    
    def get_performance_summary(self) -> Dict:
        """Get performance summary"""
        try:
            risk_metrics = self.risk_manager.get_risk_metrics()
            
            if self.execution_history:
                recent_trades = self.execution_history[-20:]  # Last 20 trades
                recent_pnl = [trade.get('pnl', 0) for trade in recent_trades if 'pnl' in trade]
                
                return {
                    'total_trades': risk_metrics['total_trades'],
                    'win_rate': risk_metrics['win_rate'],
                    'total_pnl': risk_metrics['total_pnl'],
                    'current_balance': risk_metrics['current_balance'],
                    'max_drawdown': risk_metrics['current_drawdown'],
                    'recent_avg_pnl': sum(recent_pnl) / len(recent_pnl) if recent_pnl else 0,
                    'consecutive_losses': risk_metrics['current_consecutive_losses'],
                    'open_positions': risk_metrics['open_positions']
                }
            else:
                return {
                    'total_trades': 0,
                    'win_rate': 0,
                    'total_pnl': 0,
                    'current_balance': risk_metrics['current_balance'],
                    'max_drawdown': 0,
                    'recent_avg_pnl': 0,
                    'consecutive_losses': 0,
                    'open_positions': 0
                }
                
        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {}