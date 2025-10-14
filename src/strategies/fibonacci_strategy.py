"""
Fibonacci retracement strategy implementation
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from loguru import logger

from .base_strategy import BaseStrategy, TradingSignal, SignalType


class FibonacciStrategy(BaseStrategy):
    """
    Fibonacci retracement strategy for trading price reversals at key levels
    
    This strategy uses Fibonacci retracement levels to identify potential
    support and resistance areas where price might reverse.
    """
    
    def __init__(self):
        super().__init__("Fibonacci")
        
        # Default parameters
        self.parameters = {
            'swing_lookback': 50,        # Period to identify swing highs/lows
            'min_swing_size': 0.02,      # Minimum swing size (2%)
            'fib_tolerance': 0.003,      # Tolerance around Fibonacci levels (0.3%)
            'key_levels': [0.236, 0.382, 0.5, 0.618, 0.786],  # Key Fibonacci levels
            'volume_confirmation': 1.2,   # Volume multiplier for confirmation
            'rsi_filter': True,          # Use RSI filter
            'rsi_bullish_max': 60,       # Maximum RSI for bullish signals
            'rsi_bearish_min': 40,       # Minimum RSI for bearish signals
            'trend_alignment': True,     # Require trend alignment
            'profit_target_ratio': 1.5,  # Profit target as ratio of risk
            'stop_loss_buffer': 0.005,   # Buffer beyond Fibonacci level for stop
            'min_confidence': 0.5
        }
    
    def generate_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """Generate Fibonacci retracement signal"""
        try:
            if len(data) < self.parameters['swing_lookback'] + 10:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_price = data['close'].iloc[-1]
            
            # Get indicators
            rsi = indicators.get('rsi', pd.Series())
            ema_12 = indicators.get('ema_12', pd.Series())
            ema_26 = indicators.get('ema_26', pd.Series())
            
            # Identify swing high and low
            swing_points = self._identify_swing_points(data)
            if not swing_points:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Calculate Fibonacci levels
            fib_levels = self._calculate_fibonacci_levels(swing_points)
            if not fib_levels:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Check if price is near a Fibonacci level
            level_info = self._check_fibonacci_level(current_price, fib_levels)
            if not level_info['near_level']:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            # Determine trend direction
            trend_info = self._determine_trend(data, ema_12, ema_26)
            
            # Volume analysis
            volume = data['volume'].iloc[-1]
            avg_volume = data['volume'].rolling(20).mean().iloc[-1]
            
            signal_type = SignalType.HOLD
            confidence = 0.0
            stop_loss = None
            take_profit = None
            
            # Generate signals based on Fibonacci level and trend
            if level_info['level_type'] == 'support' and trend_info['direction'] in ['up', 'neutral']:
                # Bullish signal at Fibonacci support
                if self._validate_bullish_conditions(rsi, volume, avg_volume):
                    signal_type = SignalType.BUY
                    stop_loss = level_info['level_price'] * (1 - self.parameters['stop_loss_buffer'])
                    risk_distance = current_price - stop_loss
                    take_profit = current_price + (risk_distance * self.parameters['profit_target_ratio'])
                    
                    confidence = self._calculate_fibonacci_confidence(
                        'bullish', level_info, trend_info, rsi, volume, avg_volume
                    )
            
            elif level_info['level_type'] == 'resistance' and trend_info['direction'] in ['down', 'neutral']:
                # Bearish signal at Fibonacci resistance
                if self._validate_bearish_conditions(rsi, volume, avg_volume):
                    signal_type = SignalType.SELL
                    stop_loss = level_info['level_price'] * (1 + self.parameters['stop_loss_buffer'])
                    risk_distance = stop_loss - current_price
                    take_profit = current_price - (risk_distance * self.parameters['profit_target_ratio'])
                    
                    confidence = self._calculate_fibonacci_confidence(
                        'bearish', level_info, trend_info, rsi, volume, avg_volume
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
                    'fibonacci_level': level_info['level_value'],
                    'level_price': level_info['level_price'],
                    'level_type': level_info['level_type'],
                    'distance_to_level': level_info['distance'],
                    'swing_high': swing_points['high'],
                    'swing_low': swing_points['low'],
                    'trend_direction': trend_info['direction'],
                    'volume_ratio': volume / avg_volume,
                    'strategy': 'fibonacci'
                }
            )
            
            self.last_signal = signal
            return signal
            
        except Exception as e:
            logger.error(f"Error generating Fibonacci signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _identify_swing_points(self, data: pd.DataFrame) -> Dict:
        """Identify significant swing high and low points"""
        try:
            lookback = self.parameters['swing_lookback']
            recent_data = data.tail(lookback)
            
            # Find the highest high and lowest low in the lookback period
            swing_high = recent_data['high'].max()
            swing_low = recent_data['low'].min()
            
            # Get the indices of swing points
            swing_high_idx = recent_data['high'].idxmax()
            swing_low_idx = recent_data['low'].idxmin()
            
            # Calculate swing size
            swing_size = (swing_high - swing_low) / swing_low
            
            # Validate swing size
            if swing_size < self.parameters['min_swing_size']:
                return {}
            
            # Determine swing direction (which came first)
            swing_direction = 'up' if swing_low_idx < swing_high_idx else 'down'
            
            return {
                'high': swing_high,
                'low': swing_low,
                'high_idx': swing_high_idx,
                'low_idx': swing_low_idx,
                'size': swing_size,
                'direction': swing_direction
            }
            
        except Exception as e:
            logger.error(f"Error identifying swing points: {e}")
            return {}
    
    def _calculate_fibonacci_levels(self, swing_points: Dict) -> Dict:
        """Calculate Fibonacci retracement levels"""
        try:
            swing_high = swing_points['high']
            swing_low = swing_points['low']
            swing_range = swing_high - swing_low
            
            fib_levels = {}
            
            # Calculate retracement levels from swing high
            for level in self.parameters['key_levels']:
                fib_price = swing_high - (swing_range * level)
                fib_levels[level] = {
                    'price': fib_price,
                    'type': 'support' if swing_points['direction'] == 'up' else 'resistance'
                }
            
            # Add 0% (swing high) and 100% (swing low) levels
            fib_levels[0.0] = {
                'price': swing_high,
                'type': 'resistance'
            }
            fib_levels[1.0] = {
                'price': swing_low,
                'type': 'support'
            }
            
            return fib_levels
            
        except Exception as e:
            logger.error(f"Error calculating Fibonacci levels: {e}")
            return {}
    
    def _check_fibonacci_level(self, current_price: float, fib_levels: Dict) -> Dict:
        """Check if current price is near a Fibonacci level"""
        try:
            tolerance = self.parameters['fib_tolerance']
            
            for level_value, level_data in fib_levels.items():
                level_price = level_data['price']
                distance = abs(current_price - level_price) / level_price
                
                if distance <= tolerance:
                    return {
                        'near_level': True,
                        'level_value': level_value,
                        'level_price': level_price,
                        'level_type': level_data['type'],
                        'distance': distance
                    }
            
            return {'near_level': False}
            
        except Exception as e:
            logger.error(f"Error checking Fibonacci level: {e}")
            return {'near_level': False}
    
    def _determine_trend(self, data: pd.DataFrame, ema_12: pd.Series, ema_26: pd.Series) -> Dict:
        """Determine current trend direction"""
        try:
            if ema_12.empty or ema_26.empty:
                return {'direction': 'neutral', 'strength': 0.0}
            
            current_ema_12 = ema_12.iloc[-1]
            current_ema_26 = ema_26.iloc[-1]
            current_price = data['close'].iloc[-1]
            
            # Determine trend based on EMA relationship
            if current_ema_12 > current_ema_26 and current_price > current_ema_12:
                direction = 'up'
                strength = (current_ema_12 - current_ema_26) / current_ema_26
            elif current_ema_12 < current_ema_26 and current_price < current_ema_12:
                direction = 'down'
                strength = (current_ema_26 - current_ema_12) / current_ema_12
            else:
                direction = 'neutral'
                strength = 0.0
            
            return {
                'direction': direction,
                'strength': abs(strength)
            }
            
        except Exception as e:
            logger.error(f"Error determining trend: {e}")
            return {'direction': 'neutral', 'strength': 0.0}
    
    def _validate_bullish_conditions(self, rsi: pd.Series, volume: float, avg_volume: float) -> bool:
        """Validate conditions for bullish Fibonacci signal"""
        try:
            # RSI filter
            if self.parameters['rsi_filter'] and not rsi.empty:
                current_rsi = rsi.iloc[-1]
                if current_rsi > self.parameters['rsi_bullish_max']:
                    return False
            
            # Volume confirmation
            volume_confirmed = volume > avg_volume * self.parameters['volume_confirmation']
            
            return volume_confirmed
            
        except Exception as e:
            logger.error(f"Error validating bullish conditions: {e}")
            return False
    
    def _validate_bearish_conditions(self, rsi: pd.Series, volume: float, avg_volume: float) -> bool:
        """Validate conditions for bearish Fibonacci signal"""
        try:
            # RSI filter
            if self.parameters['rsi_filter'] and not rsi.empty:
                current_rsi = rsi.iloc[-1]
                if current_rsi < self.parameters['rsi_bearish_min']:
                    return False
            
            # Volume confirmation
            volume_confirmed = volume > avg_volume * self.parameters['volume_confirmation']
            
            return volume_confirmed
            
        except Exception as e:
            logger.error(f"Error validating bearish conditions: {e}")
            return False
    
    def _calculate_fibonacci_confidence(self, signal_type: str, level_info: Dict, 
                                      trend_info: Dict, rsi: pd.Series, 
                                      volume: float, avg_volume: float) -> float:
        """Calculate confidence for Fibonacci signal"""
        try:
            confidence = 0.0
            
            # Level importance component (key levels have higher confidence)
            level_value = level_info['level_value']
            if level_value in [0.382, 0.5, 0.618]:  # Key retracement levels
                level_score = 1.0
            elif level_value in [0.236, 0.786]:     # Secondary levels
                level_score = 0.8
            else:                                    # Other levels
                level_score = 0.6
            
            confidence += level_score * 0.3
            
            # Distance to level component (closer = higher confidence)
            distance_score = 1.0 - (level_info['distance'] / self.parameters['fib_tolerance'])
            confidence += distance_score * 0.25
            
            # Trend alignment component
            if self.parameters['trend_alignment']:
                if ((signal_type == 'bullish' and trend_info['direction'] == 'up') or
                    (signal_type == 'bearish' and trend_info['direction'] == 'down')):
                    trend_score = 1.0 + trend_info['strength']  # Bonus for strong trend alignment
                elif trend_info['direction'] == 'neutral':
                    trend_score = 0.7  # Neutral trend is acceptable
                else:
                    trend_score = 0.3  # Counter-trend trades have lower confidence
                
                confidence += min(trend_score, 1.0) * 0.2
            
            # RSI component
            if not rsi.empty:
                current_rsi = rsi.iloc[-1]
                if signal_type == 'bullish':
                    rsi_score = (self.parameters['rsi_bullish_max'] - current_rsi) / self.parameters['rsi_bullish_max']
                else:  # bearish
                    rsi_score = current_rsi / self.parameters['rsi_bearish_min']
                
                confidence += min(max(rsi_score, 0), 1.0) * 0.15
            
            # Volume component
            volume_score = min((volume / avg_volume - 1) / 1.5, 1.0)
            confidence += max(volume_score, 0) * 0.1
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating Fibonacci confidence: {e}")
            return 0.0
    
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """Calculate position size for Fibonacci trading"""
        try:
            if signal.signal_type == SignalType.HOLD:
                return 0.0
            
            # Risk-based position sizing
            risk_amount = balance * risk_per_trade
            
            # Calculate stop loss distance
            if signal.stop_loss:
                stop_distance = abs(current_price - signal.stop_loss) / current_price
            else:
                stop_distance = self.parameters['stop_loss_buffer'] * 2  # Default stop distance
            
            # Position size based on risk
            position_size = risk_amount / (stop_distance * current_price)
            
            # Apply confidence scaling
            position_size *= signal.confidence
            
            # Fibonacci trades often have well-defined risk/reward, can be more aggressive
            if signal.confidence > 0.7:
                position_size *= 1.1
            
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0
    
    def is_suitable_for_market(self, indicators: Dict, market_condition: Dict) -> bool:
        """Check if current market conditions are suitable for Fibonacci trading"""
        try:
            # Fibonacci strategy works in all market conditions but needs trending moves
            # to establish meaningful swing points
            volatility = market_condition.get('volatility', 'medium')
            
            # Need at least medium volatility for meaningful swings
            if volatility == 'low':
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking market suitability: {e}")
            return True