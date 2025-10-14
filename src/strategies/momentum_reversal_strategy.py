"""
Momentum reversal strategy implementation
"""
import pandas as pd
import numpy as np
from typing import Dict
from loguru import logger

from .base_strategy import BaseStrategy, TradingSignal, SignalType


class MomentumReversalStrategy(BaseStrategy):
    """
    Momentum reversal strategy for trading price overextensions
    
    This strategy identifies when price has moved too far too fast
    and is likely to revert to normal levels.
    """
    
    def __init__(self):
        super().__init__("Momentum Reversal")
        
        # Default parameters
        self.parameters = {
            'rsi_overbought': 75,       # RSI overbought level
            'rsi_oversold': 25,         # RSI oversold level
            'bb_extreme_threshold': 0.95, # How close to BB bands for extreme
            'momentum_period': 10,       # Period for momentum calculation
            'momentum_threshold': 0.02,  # Minimum momentum for reversal
            'volume_confirmation': 1.3,  # Volume multiplier for confirmation
            'divergence_lookback': 5,    # Periods to look for divergence
            'stoch_overbought': 80,      # Stochastic overbought
            'stoch_oversold': 20,        # Stochastic oversold
            'profit_target': 0.012,      # 1.2% profit target
            'stop_loss': 0.006,          # 0.6% stop loss
            'min_confidence': 0.6
        }
    
    def generate_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """Generate momentum reversal signal"""
        try:
            if len(data) < 30:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_price = data['close'].iloc[-1]
            
            # Get indicators
            rsi = indicators.get('rsi', pd.Series())
            bb = indicators.get('bb', {})
            stoch = indicators.get('stoch', {})
            momentum_indicators = indicators.get('momentum', {})
            
            if rsi.empty or not bb or not stoch:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_rsi = rsi.iloc[-1]
            bb_upper = bb['upper'].iloc[-1]
            bb_lower = bb['lower'].iloc[-1]
            stoch_k = stoch['k'].iloc[-1] if not stoch['k'].empty else 50
            stoch_d = stoch['d'].iloc[-1] if not stoch['d'].empty else 50
            
            # Calculate momentum
            momentum_info = self._calculate_momentum(data)
            
            # Calculate position relative to Bollinger Bands
            bb_position = (current_price - bb_lower) / (bb_upper - bb_lower)
            
            # Check for divergence
            divergence_info = self._check_divergence(data, rsi)
            
            # Volume analysis
            volume = data['volume'].iloc[-1]
            avg_volume = data['volume'].rolling(20).mean().iloc[-1]
            
            signal_type = SignalType.HOLD
            confidence = 0.0
            stop_loss = None
            take_profit = None
            
            # Bearish reversal conditions (sell signal)
            if (current_rsi > self.parameters['rsi_overbought'] and
                bb_position > self.parameters['bb_extreme_threshold'] and
                stoch_k > self.parameters['stoch_overbought'] and
                momentum_info['is_extreme'] and momentum_info['direction'] == 'up'):
                
                signal_type = SignalType.SELL
                confidence = self._calculate_reversal_confidence(
                    'bearish', current_rsi, bb_position, stoch_k, stoch_d,
                    momentum_info, divergence_info, volume, avg_volume
                )
                stop_loss = current_price * (1 + self.parameters['stop_loss'])
                take_profit = current_price * (1 - self.parameters['profit_target'])
            
            # Bullish reversal conditions (buy signal)
            elif (current_rsi < self.parameters['rsi_oversold'] and
                  bb_position < (1 - self.parameters['bb_extreme_threshold']) and
                  stoch_k < self.parameters['stoch_oversold'] and
                  momentum_info['is_extreme'] and momentum_info['direction'] == 'down'):
                
                signal_type = SignalType.BUY
                confidence = self._calculate_reversal_confidence(
                    'bullish', current_rsi, bb_position, stoch_k, stoch_d,
                    momentum_info, divergence_info, volume, avg_volume
                )
                stop_loss = current_price * (1 - self.parameters['stop_loss'])
                take_profit = current_price * (1 + self.parameters['profit_target'])
            
            # Boost confidence for divergence
            if divergence_info['has_divergence'] and signal_type != SignalType.HOLD:
                confidence *= 1.2
            
            # Ensure minimum confidence
            if confidence < self.parameters['min_confidence']:
                signal_type = SignalType.HOLD
                confidence = 0.0
            
            signal = TradingSignal(
                signal_type=signal_type,
                confidence=confidence,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                metadata={
                    'rsi': current_rsi,
                    'bb_position': bb_position,
                    'stoch_k': stoch_k,
                    'momentum_strength': momentum_info['strength'],
                    'has_divergence': divergence_info['has_divergence'],
                    'volume_ratio': volume / avg_volume,
                    'strategy': 'momentum_reversal'
                }
            )
            
            self.last_signal = signal
            return signal
            
        except Exception as e:
            logger.error(f"Error generating momentum reversal signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _calculate_momentum(self, data: pd.DataFrame) -> Dict:
        """Calculate price momentum"""
        try:
            period = self.parameters['momentum_period']
            current_price = data['close'].iloc[-1]
            past_price = data['close'].iloc[-period]
            
            momentum = (current_price - past_price) / past_price
            momentum_strength = abs(momentum)
            
            # Determine if momentum is extreme
            is_extreme = momentum_strength > self.parameters['momentum_threshold']
            direction = 'up' if momentum > 0 else 'down'
            
            # Calculate momentum acceleration (second derivative)
            if len(data) >= period * 2:
                mid_price = data['close'].iloc[-period // 2]
                early_momentum = (mid_price - past_price) / past_price
                recent_momentum = (current_price - mid_price) / mid_price
                acceleration = recent_momentum - early_momentum
            else:
                acceleration = 0
            
            return {
                'momentum': momentum,
                'strength': momentum_strength,
                'is_extreme': is_extreme,
                'direction': direction,
                'acceleration': acceleration
            }
            
        except Exception as e:
            logger.error(f"Error calculating momentum: {e}")
            return {
                'momentum': 0,
                'strength': 0,
                'is_extreme': False,
                'direction': 'neutral',
                'acceleration': 0
            }
    
    def _check_divergence(self, data: pd.DataFrame, rsi: pd.Series) -> Dict:
        """Check for price-RSI divergence"""
        try:
            lookback = self.parameters['divergence_lookback']
            
            if len(data) < lookback * 2 or len(rsi) < lookback * 2:
                return {'has_divergence': False, 'type': 'none'}
            
            # Get recent price and RSI data
            recent_prices = data['close'].tail(lookback)
            recent_rsi = rsi.tail(lookback)
            
            # Check for bullish divergence (price making lower lows, RSI making higher lows)
            price_trend = recent_prices.iloc[-1] - recent_prices.iloc[0]
            rsi_trend = recent_rsi.iloc[-1] - recent_rsi.iloc[0]
            
            # Bullish divergence: price down, RSI up
            bullish_divergence = price_trend < 0 and rsi_trend > 0
            
            # Bearish divergence: price up, RSI down
            bearish_divergence = price_trend > 0 and rsi_trend < 0
            
            has_divergence = bullish_divergence or bearish_divergence
            divergence_type = 'bullish' if bullish_divergence else ('bearish' if bearish_divergence else 'none')
            
            return {
                'has_divergence': has_divergence,
                'type': divergence_type,
                'price_trend': price_trend,
                'rsi_trend': rsi_trend
            }
            
        except Exception as e:
            logger.error(f"Error checking divergence: {e}")
            return {'has_divergence': False, 'type': 'none'}
    
    def _calculate_reversal_confidence(self, reversal_type: str, rsi: float, bb_position: float,
                                     stoch_k: float, stoch_d: float, momentum_info: Dict,
                                     divergence_info: Dict, volume: float, avg_volume: float) -> float:
        """Calculate confidence for reversal signal"""
        try:
            confidence = 0.0
            
            # RSI component
            if reversal_type == 'bearish':
                rsi_score = (rsi - self.parameters['rsi_overbought']) / (100 - self.parameters['rsi_overbought'])
                bb_score = bb_position
            else:  # bullish
                rsi_score = (self.parameters['rsi_oversold'] - rsi) / self.parameters['rsi_oversold']
                bb_score = 1 - bb_position
            
            confidence += min(rsi_score, 1.0) * 0.25
            
            # Bollinger Bands component
            confidence += min(bb_score, 1.0) * 0.2
            
            # Stochastic component
            if reversal_type == 'bearish':
                stoch_score = (stoch_k - self.parameters['stoch_overbought']) / (100 - self.parameters['stoch_overbought'])
            else:  # bullish
                stoch_score = (self.parameters['stoch_oversold'] - stoch_k) / self.parameters['stoch_oversold']
            
            confidence += min(max(stoch_score, 0), 1.0) * 0.15
            
            # Momentum component
            momentum_score = min(momentum_info['strength'] / self.parameters['momentum_threshold'], 1.0)
            confidence += momentum_score * 0.2
            
            # Volume component
            volume_score = min((volume / avg_volume - 1) / 1.5, 1.0)
            confidence += max(volume_score, 0) * 0.1
            
            # Divergence bonus
            if divergence_info['has_divergence']:
                if ((reversal_type == 'bullish' and divergence_info['type'] == 'bullish') or
                    (reversal_type == 'bearish' and divergence_info['type'] == 'bearish')):
                    confidence += 0.1
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating reversal confidence: {e}")
            return 0.0
    
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """Calculate position size for momentum reversal trading"""
        try:
            if signal.signal_type == SignalType.HOLD:
                return 0.0
            
            # Risk-based position sizing
            risk_amount = balance * risk_per_trade
            
            # Calculate stop loss distance
            if signal.stop_loss:
                stop_distance = abs(current_price - signal.stop_loss) / current_price
            else:
                stop_distance = self.parameters['stop_loss']
            
            # Position size based on risk
            position_size = risk_amount / (stop_distance * current_price)
            
            # Apply confidence scaling
            position_size *= signal.confidence
            
            # Reversal trades can be more aggressive with high confidence
            if signal.confidence > 0.8:
                position_size *= 1.1
            
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0
    
    def is_suitable_for_market(self, indicators: Dict, market_condition: Dict) -> bool:
        """Check if current market conditions are suitable for reversal trading"""
        try:
            # Reversal strategy works best in high volatility markets
            volatility = market_condition.get('volatility', 'medium')
            
            # Need sufficient volatility for meaningful reversals
            if volatility == 'low':
                return False
            
            # Check if market is showing signs of overextension
            rsi = indicators.get('rsi', pd.Series())
            if not rsi.empty:
                current_rsi = rsi.iloc[-1]
                # Look for extreme RSI readings
                if (current_rsi > self.parameters['rsi_overbought'] or 
                    current_rsi < self.parameters['rsi_oversold']):
                    return True
            
            return volatility in ['medium', 'high']
            
        except Exception as e:
            logger.error(f"Error checking market suitability: {e}")
            return True