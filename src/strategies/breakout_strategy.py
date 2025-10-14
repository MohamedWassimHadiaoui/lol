"""
Breakout strategy implementation
"""
import pandas as pd
import numpy as np
from typing import Dict
from loguru import logger

from .base_strategy import BaseStrategy, TradingSignal, SignalType


class BreakoutStrategy(BaseStrategy):
    """
    Breakout strategy for trading price breakouts from consolidation zones
    
    This strategy identifies when price breaks above resistance or below support
    levels with strong volume confirmation.
    """
    
    def __init__(self):
        super().__init__("Breakout")
        
        # Default parameters
        self.parameters = {
            'lookback_period': 20,      # Period for identifying support/resistance
            'breakout_threshold': 0.002, # Minimum breakout percentage
            'volume_confirmation': 1.8,  # Volume multiplier for confirmation
            'consolidation_period': 10,  # Minimum consolidation period
            'max_consolidation_range': 0.03,  # Maximum range for consolidation
            'rsi_filter': True,         # Use RSI filter
            'rsi_breakout_min': 45,     # Minimum RSI for upward breakout
            'rsi_breakout_max': 55,     # Maximum RSI for downward breakout
            'profit_target': 0.015,     # 1.5% profit target
            'stop_loss': 0.008,         # 0.8% stop loss
            'min_confidence': 0.5
        }
    
    def generate_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """Generate breakout signal"""
        try:
            if len(data) < self.parameters['lookback_period'] + 10:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_price = data['close'].iloc[-1]
            
            # Get indicators
            rsi = indicators.get('rsi', pd.Series())
            volume = data['volume'].iloc[-1]
            avg_volume = data['volume'].rolling(20).mean().iloc[-1]
            
            # Identify support and resistance levels
            sr_levels = self._identify_support_resistance(data)
            if not sr_levels:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Check for consolidation
            consolidation_info = self._check_consolidation(data, sr_levels)
            if not consolidation_info['is_consolidating']:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Check for breakout
            breakout_info = self._detect_breakout(data, sr_levels, current_price)
            
            signal_type = SignalType.HOLD
            confidence = 0.0
            stop_loss = None
            take_profit = None
            
            if breakout_info['type'] != 'none':
                # Volume confirmation
                volume_confirmed = volume > avg_volume * self.parameters['volume_confirmation']
                
                # RSI filter (optional)
                rsi_confirmed = True
                if self.parameters['rsi_filter'] and not rsi.empty:
                    current_rsi = rsi.iloc[-1]
                    if breakout_info['type'] == 'upward':
                        rsi_confirmed = current_rsi >= self.parameters['rsi_breakout_min']
                    else:  # downward
                        rsi_confirmed = current_rsi <= self.parameters['rsi_breakout_max']
                
                if volume_confirmed and rsi_confirmed:
                    if breakout_info['type'] == 'upward':
                        signal_type = SignalType.BUY
                        stop_loss = sr_levels['support'] * 0.998  # Slightly below support
                        take_profit = current_price * (1 + self.parameters['profit_target'])
                    else:  # downward
                        signal_type = SignalType.SELL
                        stop_loss = sr_levels['resistance'] * 1.002  # Slightly above resistance
                        take_profit = current_price * (1 - self.parameters['profit_target'])
                    
                    confidence = self._calculate_breakout_confidence(
                        breakout_info, consolidation_info, volume, avg_volume, rsi
                    )
            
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
                    'breakout_type': breakout_info['type'],
                    'breakout_strength': breakout_info['strength'],
                    'consolidation_duration': consolidation_info['duration'],
                    'volume_ratio': volume / avg_volume,
                    'support_level': sr_levels.get('support'),
                    'resistance_level': sr_levels.get('resistance'),
                    'strategy': 'breakout'
                }
            )
            
            self.last_signal = signal
            return signal
            
        except Exception as e:
            logger.error(f"Error generating breakout signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _identify_support_resistance(self, data: pd.DataFrame) -> Dict:
        """Identify support and resistance levels"""
        try:
            lookback = self.parameters['lookback_period']
            recent_data = data.tail(lookback)
            
            # Find local highs and lows
            highs = recent_data['high'].rolling(window=3, center=True).max()
            lows = recent_data['low'].rolling(window=3, center=True).min()
            
            # Identify significant levels
            resistance_candidates = []
            support_candidates = []
            
            for i in range(1, len(recent_data) - 1):
                if recent_data['high'].iloc[i] == highs.iloc[i]:
                    resistance_candidates.append(recent_data['high'].iloc[i])
                if recent_data['low'].iloc[i] == lows.iloc[i]:
                    support_candidates.append(recent_data['low'].iloc[i])
            
            if not resistance_candidates or not support_candidates:
                return {}
            
            # Use the most recent significant levels
            resistance = max(resistance_candidates[-3:]) if len(resistance_candidates) >= 3 else max(resistance_candidates)
            support = min(support_candidates[-3:]) if len(support_candidates) >= 3 else min(support_candidates)
            
            return {
                'resistance': resistance,
                'support': support,
                'range': resistance - support
            }
            
        except Exception as e:
            logger.error(f"Error identifying support/resistance: {e}")
            return {}
    
    def _check_consolidation(self, data: pd.DataFrame, sr_levels: Dict) -> Dict:
        """Check if price is in consolidation phase"""
        try:
            if not sr_levels:
                return {'is_consolidating': False, 'duration': 0}
            
            consolidation_period = self.parameters['consolidation_period']
            recent_data = data.tail(consolidation_period)
            
            resistance = sr_levels['resistance']
            support = sr_levels['support']
            range_size = (resistance - support) / support
            
            # Check if range is within acceptable consolidation range
            if range_size > self.parameters['max_consolidation_range']:
                return {'is_consolidating': False, 'duration': 0}
            
            # Check if price has been trading within the range
            within_range_count = 0
            for _, row in recent_data.iterrows():
                if support <= row['low'] and row['high'] <= resistance:
                    within_range_count += 1
            
            consolidation_ratio = within_range_count / len(recent_data)
            is_consolidating = consolidation_ratio >= 0.7  # 70% of time within range
            
            return {
                'is_consolidating': is_consolidating,
                'duration': within_range_count,
                'range_size': range_size,
                'consolidation_ratio': consolidation_ratio
            }
            
        except Exception as e:
            logger.error(f"Error checking consolidation: {e}")
            return {'is_consolidating': False, 'duration': 0}
    
    def _detect_breakout(self, data: pd.DataFrame, sr_levels: Dict, current_price: float) -> Dict:
        """Detect breakout from consolidation"""
        try:
            if not sr_levels:
                return {'type': 'none', 'strength': 0.0}
            
            resistance = sr_levels['resistance']
            support = sr_levels['support']
            threshold = self.parameters['breakout_threshold']
            
            # Check for upward breakout
            if current_price > resistance * (1 + threshold):
                strength = (current_price - resistance) / resistance
                return {'type': 'upward', 'strength': strength}
            
            # Check for downward breakout
            elif current_price < support * (1 - threshold):
                strength = (support - current_price) / support
                return {'type': 'downward', 'strength': strength}
            
            return {'type': 'none', 'strength': 0.0}
            
        except Exception as e:
            logger.error(f"Error detecting breakout: {e}")
            return {'type': 'none', 'strength': 0.0}
    
    def _calculate_breakout_confidence(self, breakout_info: Dict, consolidation_info: Dict,
                                     volume: float, avg_volume: float, rsi: pd.Series) -> float:
        """Calculate confidence for breakout signal"""
        try:
            confidence = 0.0
            
            # Breakout strength component
            strength_score = min(breakout_info['strength'] / 0.01, 1.0)  # Normalize to 1% breakout
            confidence += strength_score * 0.3
            
            # Consolidation quality component
            consolidation_score = min(consolidation_info['consolidation_ratio'], 1.0)
            confidence += consolidation_score * 0.25
            
            # Consolidation duration component
            duration_score = min(consolidation_info['duration'] / self.parameters['consolidation_period'], 1.0)
            confidence += duration_score * 0.15
            
            # Volume confirmation component
            volume_score = min((volume / avg_volume - 1) / 1.5, 1.0)  # Normalize to 1.5x volume
            confidence += volume_score * 0.25
            
            # RSI component (if available)
            if not rsi.empty:
                current_rsi = rsi.iloc[-1]
                if breakout_info['type'] == 'upward':
                    rsi_score = min((current_rsi - 50) / 30, 1.0)  # Normalize RSI above 50
                else:  # downward
                    rsi_score = min((50 - current_rsi) / 30, 1.0)  # Normalize RSI below 50
                confidence += max(rsi_score, 0) * 0.05
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating breakout confidence: {e}")
            return 0.0
    
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """Calculate position size for breakout trading"""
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
            
            # Breakout trades can use larger position sizes due to clearer signals
            breakout_multiplier = 1.2  # Use 120% of calculated size for strong breakouts
            if signal.confidence > 0.8:
                position_size *= breakout_multiplier
            
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0
    
    def is_suitable_for_market(self, indicators: Dict, market_condition: Dict) -> bool:
        """Check if current market conditions are suitable for breakout trading"""
        try:
            # Breakout strategy works best in trending markets after consolidation
            volatility = market_condition.get('volatility', 'medium')
            trend = market_condition.get('trend', 'sideways')
            
            # Need sufficient volatility for meaningful breakouts
            if volatility == 'low':
                return False
            
            # Works in all trend conditions, but particularly good in trending markets
            return True
            
        except Exception as e:
            logger.error(f"Error checking market suitability: {e}")
            return True