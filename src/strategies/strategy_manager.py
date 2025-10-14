"""
Strategy manager for coordinating multiple trading strategies
"""
import pandas as pd
from typing import Dict, List, Optional
from loguru import logger

from .base_strategy import BaseStrategy, TradingSignal, SignalType
from .scalping_strategy import ScalpingStrategy
from .breakout_strategy import BreakoutStrategy
from .momentum_reversal_strategy import MomentumReversalStrategy
from .fibonacci_strategy import FibonacciStrategy
from ..utils.technical_indicators import MarketConditionAnalyzer


class StrategyManager:
    """
    Manages multiple trading strategies and selects the best one
    based on current market conditions
    """
    
    def __init__(self):
        self.strategies = {
            'scalping': ScalpingStrategy(),
            'breakout': BreakoutStrategy(),
            'momentum_reversal': MomentumReversalStrategy(),
            'fibonacci': FibonacciStrategy()
        }
        
        self.current_strategy = None
        self.strategy_weights = {
            'scalping': 1.0,
            'breakout': 1.0,
            'momentum_reversal': 1.0,
            'fibonacci': 1.0
        }
        
        # Strategy selection parameters
        self.selection_params = {
            'min_confidence_threshold': 0.5,
            'strategy_switch_cooldown': 300,  # 5 minutes in seconds
            'ensemble_mode': False,  # Whether to use ensemble of strategies
            'max_strategies_per_signal': 2
        }
        
        self.last_strategy_switch = None
        self.strategy_performance_history = {}
    
    def get_trading_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """
        Get the best trading signal from available strategies
        
        Args:
            data: OHLCV market data
            indicators: Technical indicators
            
        Returns:
            Best trading signal
        """
        try:
            # Analyze market conditions
            market_condition = MarketConditionAnalyzer.get_market_condition(indicators)
            
            # Get signals from all suitable strategies
            strategy_signals = self._get_all_strategy_signals(data, indicators, market_condition)
            
            if not strategy_signals:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Select best signal
            if self.selection_params['ensemble_mode']:
                best_signal = self._get_ensemble_signal(strategy_signals)
            else:
                best_signal = self._get_best_single_signal(strategy_signals)
            
            # Update current strategy
            if best_signal and best_signal.signal_type != SignalType.HOLD:
                self.current_strategy = best_signal.metadata.get('strategy')
                logger.info(f"Selected strategy: {self.current_strategy} with confidence {best_signal.confidence:.2f}")
            
            return best_signal
            
        except Exception as e:
            logger.error(f"Error getting trading signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _get_all_strategy_signals(self, data: pd.DataFrame, indicators: Dict, 
                                market_condition: Dict) -> Dict[str, TradingSignal]:
        """Get signals from all suitable strategies"""
        try:
            strategy_signals = {}
            
            for name, strategy in self.strategies.items():
                if not strategy.is_active:
                    continue
                
                # Check if strategy is suitable for current market conditions
                if hasattr(strategy, 'is_suitable_for_market'):
                    if not strategy.is_suitable_for_market(indicators, market_condition):
                        continue
                
                # Generate signal
                signal = strategy.generate_signal(data, indicators)
                
                # Validate signal
                if strategy.validate_signal(signal, data):
                    # Apply strategy weight
                    weighted_confidence = signal.confidence * self.strategy_weights.get(name, 1.0)
                    signal.confidence = min(weighted_confidence, 1.0)
                    
                    strategy_signals[name] = signal
                    logger.debug(f"Strategy {name} generated signal: {signal}")
            
            return strategy_signals
            
        except Exception as e:
            logger.error(f"Error getting strategy signals: {e}")
            return {}
    
    def _get_best_single_signal(self, strategy_signals: Dict[str, TradingSignal]) -> TradingSignal:
        """Select the best single signal from available strategies"""
        try:
            if not strategy_signals:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Filter signals by minimum confidence
            valid_signals = {
                name: signal for name, signal in strategy_signals.items()
                if signal.confidence >= self.selection_params['min_confidence_threshold']
            }
            
            if not valid_signals:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Select signal with highest confidence
            best_strategy = max(valid_signals.keys(), key=lambda k: valid_signals[k].confidence)
            best_signal = valid_signals[best_strategy]
            
            # Add strategy metadata
            if best_signal.metadata is None:
                best_signal.metadata = {}
            best_signal.metadata['selected_strategy'] = best_strategy
            best_signal.metadata['available_strategies'] = list(valid_signals.keys())
            
            return best_signal
            
        except Exception as e:
            logger.error(f"Error selecting best signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _get_ensemble_signal(self, strategy_signals: Dict[str, TradingSignal]) -> TradingSignal:
        """Create ensemble signal from multiple strategies"""
        try:
            if not strategy_signals:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Filter signals by minimum confidence
            valid_signals = {
                name: signal for name, signal in strategy_signals.items()
                if signal.confidence >= self.selection_params['min_confidence_threshold']
            }
            
            if not valid_signals:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Group signals by type
            buy_signals = [s for s in valid_signals.values() if s.signal_type == SignalType.BUY]
            sell_signals = [s for s in valid_signals.values() if s.signal_type == SignalType.SELL]
            
            # Determine ensemble signal type
            if len(buy_signals) > len(sell_signals) and buy_signals:
                signal_type = SignalType.BUY
                relevant_signals = buy_signals
            elif len(sell_signals) > len(buy_signals) and sell_signals:
                signal_type = SignalType.SELL
                relevant_signals = sell_signals
            else:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Calculate ensemble confidence (weighted average)
            total_weight = sum(self.strategy_weights.get(name, 1.0) 
                             for name, signal in valid_signals.items() 
                             if signal in relevant_signals)
            
            if total_weight == 0:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            ensemble_confidence = sum(
                signal.confidence * self.strategy_weights.get(name, 1.0)
                for name, signal in valid_signals.items()
                if signal in relevant_signals
            ) / total_weight
            
            # Use the signal with highest confidence for price levels
            best_signal = max(relevant_signals, key=lambda s: s.confidence)
            
            ensemble_signal = TradingSignal(
                signal_type=signal_type,
                confidence=ensemble_confidence,
                entry_price=best_signal.entry_price,
                stop_loss=best_signal.stop_loss,
                take_profit=best_signal.take_profit,
                metadata={
                    'ensemble_mode': True,
                    'contributing_strategies': [name for name, signal in valid_signals.items() 
                                              if signal in relevant_signals],
                    'strategy_count': len(relevant_signals)
                }
            )
            
            return ensemble_signal
            
        except Exception as e:
            logger.error(f"Error creating ensemble signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def update_strategy_performance(self, strategy_name: str, trade_return: float):
        """Update performance metrics for a strategy"""
        try:
            if strategy_name in self.strategies:
                self.strategies[strategy_name].update_performance(trade_return)
                
                # Update strategy weights based on performance
                self._update_strategy_weights()
                
                logger.debug(f"Updated performance for {strategy_name}: return={trade_return:.4f}")
            
        except Exception as e:
            logger.error(f"Error updating strategy performance: {e}")
    
    def _update_strategy_weights(self):
        """Update strategy weights based on recent performance"""
        try:
            for name, strategy in self.strategies.items():
                performance = strategy.performance_metrics
                
                # Base weight on win rate and average return
                win_rate = performance.get('win_rate', 0.5)
                avg_return = performance.get('avg_return', 0.0)
                total_signals = performance.get('total_signals', 0)
                
                # Calculate weight based on performance
                if total_signals >= 10:  # Minimum trades for reliable statistics
                    # Combine win rate and average return
                    performance_score = (win_rate * 0.6) + (min(avg_return * 100, 1.0) * 0.4)
                    self.strategy_weights[name] = max(0.1, min(2.0, performance_score))
                else:
                    self.strategy_weights[name] = 1.0  # Default weight for new strategies
                
                logger.debug(f"Strategy {name} weight updated to {self.strategy_weights[name]:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating strategy weights: {e}")
    
    def get_strategy_info(self) -> Dict:
        """Get information about all strategies"""
        try:
            info = {
                'current_strategy': self.current_strategy,
                'strategy_weights': self.strategy_weights.copy(),
                'selection_params': self.selection_params.copy(),
                'strategies': {}
            }
            
            for name, strategy in self.strategies.items():
                info['strategies'][name] = strategy.get_strategy_info()
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting strategy info: {e}")
            return {}
    
    def set_strategy_parameters(self, strategy_name: str, **kwargs):
        """Set parameters for a specific strategy"""
        try:
            if strategy_name in self.strategies:
                self.strategies[strategy_name].set_parameters(**kwargs)
                logger.info(f"Updated parameters for {strategy_name}: {kwargs}")
            else:
                logger.warning(f"Strategy {strategy_name} not found")
                
        except Exception as e:
            logger.error(f"Error setting strategy parameters: {e}")
    
    def activate_strategy(self, strategy_name: str):
        """Activate a specific strategy"""
        try:
            if strategy_name in self.strategies:
                self.strategies[strategy_name].activate()
            else:
                logger.warning(f"Strategy {strategy_name} not found")
                
        except Exception as e:
            logger.error(f"Error activating strategy: {e}")
    
    def deactivate_strategy(self, strategy_name: str):
        """Deactivate a specific strategy"""
        try:
            if strategy_name in self.strategies:
                self.strategies[strategy_name].deactivate()
            else:
                logger.warning(f"Strategy {strategy_name} not found")
                
        except Exception as e:
            logger.error(f"Error deactivating strategy: {e}")
    
    def set_ensemble_mode(self, enabled: bool):
        """Enable or disable ensemble mode"""
        self.selection_params['ensemble_mode'] = enabled
        logger.info(f"Ensemble mode {'enabled' if enabled else 'disabled'}")
    
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """Calculate position size using the appropriate strategy"""
        try:
            strategy_name = signal.metadata.get('selected_strategy') or signal.metadata.get('strategy')
            
            if strategy_name and strategy_name in self.strategies:
                return self.strategies[strategy_name].calculate_position_size(
                    signal, balance, current_price, risk_per_trade
                )
            else:
                # Default position sizing
                risk_amount = balance * risk_per_trade
                stop_distance = 0.01  # Default 1% stop loss
                
                if signal.stop_loss and signal.entry_price:
                    stop_distance = abs(signal.entry_price - signal.stop_loss) / signal.entry_price
                
                position_size = risk_amount / (stop_distance * current_price)
                return position_size * signal.confidence
                
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0