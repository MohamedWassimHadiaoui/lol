"""
Scalping strategy implementation
"""
import pandas as pd
import numpy as np
from typing import Dict
from loguru import logger

from .base_strategy import BaseStrategy, TradingSignal, SignalType


class ScalpingStrategy(BaseStrategy):
    """
    Scalping strategy for high-frequency trading
    
    This strategy focuses on making many small trades to capture
    small price movements in highly liquid markets.
    """
    
    def __init__(self):
        super().__init__("Scalping")
        
        # Default parameters
        self.parameters = {
            'rsi_oversold': 30,
            'rsi_overbought': 70,
            'bb_threshold': 0.8,  # How close to bands to trigger
            'volume_multiplier': 1.5,  # Volume threshold multiplier
            'min_spread': 0.0001,  # Minimum spread for scalping
            'max_spread': 0.002,   # Maximum spread for scalping
            'profit_target': 0.003,  # 0.3% profit target
            'stop_loss': 0.002,    # 0.2% stop loss
            'min_confidence': 0.6
        }
    
    def generate_signal(self, data: pd.DataFrame, indicators: Dict) -> TradingSignal:
        """Generate scalping signal based on short-term indicators"""
        try:
            if len(data) < 20:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_price = data['close'].iloc[-1]
            
            # Get indicators
            rsi = indicators.get('rsi', pd.Series())
            bb = indicators.get('bb', {})
            macd = indicators.get('macd', {})
            volume = data['volume'].iloc[-1]
            avg_volume = data['volume'].rolling(20).mean().iloc[-1]
            
            if rsi.empty or not bb or not macd:
                return TradingSignal(SignalType.HOLD, 0.0)
            
            current_rsi = rsi.iloc[-1]
            bb_upper = bb['upper'].iloc[-1]
            bb_lower = bb['lower'].iloc[-1]
            bb_middle = bb['middle'].iloc[-1]
            macd_histogram = macd['histogram'].iloc[-1]
            
            # Calculate position relative to Bollinger Bands
            bb_position = (current_price - bb_lower) / (bb_upper - bb_lower)
            
            # Check volume condition
            volume_condition = volume > avg_volume * self.parameters['volume_multiplier']
            
            # Check spread condition (using bid-ask spread approximation)
            spread = (data['high'].iloc[-1] - data['low'].iloc[-1]) / current_price
            spread_condition = (self.parameters['min_spread'] <= spread <= self.parameters['max_spread'])
            
            signal_type = SignalType.HOLD
            confidence = 0.0
            stop_loss = None
            take_profit = None
            
            # Buy signal conditions
            if (current_rsi < self.parameters['rsi_oversold'] and
                bb_position < (1 - self.parameters['bb_threshold']) and
                macd_histogram > 0 and
                volume_condition and spread_condition):
                
                signal_type = SignalType.BUY
                confidence = self._calculate_buy_confidence(current_rsi, bb_position, macd_histogram, volume, avg_volume)
                stop_loss = current_price * (1 - self.parameters['stop_loss'])
                take_profit = current_price * (1 + self.parameters['profit_target'])
            
            # Sell signal conditions
            elif (current_rsi > self.parameters['rsi_overbought'] and
                  bb_position > self.parameters['bb_threshold'] and
                  macd_histogram < 0 and
                  volume_condition and spread_condition):
                
                signal_type = SignalType.SELL
                confidence = self._calculate_sell_confidence(current_rsi, bb_position, macd_histogram, volume, avg_volume)
                stop_loss = current_price * (1 + self.parameters['stop_loss'])
                take_profit = current_price * (1 - self.parameters['profit_target'])
            
            # Additional scalping conditions
            if signal_type != SignalType.HOLD:
                # Check for momentum confirmation
                price_momentum = (current_price - data['close'].iloc[-5]) / data['close'].iloc[-5]
                
                if signal_type == SignalType.BUY and price_momentum > 0:
                    confidence *= 1.1  # Boost confidence for momentum alignment
                elif signal_type == SignalType.SELL and price_momentum < 0:
                    confidence *= 1.1
                else:
                    confidence *= 0.9  # Reduce confidence for momentum divergence
            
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
                    'macd_histogram': macd_histogram,
                    'volume_ratio': volume / avg_volume,
                    'spread': spread,
                    'strategy': 'scalping'
                }
            )
            
            self.last_signal = signal
            return signal
            
        except Exception as e:
            logger.error(f"Error generating scalping signal: {e}")
            return TradingSignal(SignalType.HOLD, 0.0)
    
    def _calculate_buy_confidence(self, rsi: float, bb_position: float, 
                                macd_histogram: float, volume: float, avg_volume: float) -> float:
        """Calculate confidence for buy signal"""
        try:
            confidence = 0.0
            
            # RSI component (stronger signal when more oversold)
            rsi_score = (self.parameters['rsi_oversold'] - rsi) / self.parameters['rsi_oversold']
            confidence += rsi_score * 0.3
            
            # Bollinger Bands component (stronger when closer to lower band)
            bb_score = 1 - bb_position
            confidence += bb_score * 0.3
            
            # MACD component
            macd_score = min(abs(macd_histogram) / 0.001, 1.0)  # Normalize
            confidence += macd_score * 0.2
            
            # Volume component
            volume_score = min((volume / avg_volume - 1) / 2, 1.0)
            confidence += volume_score * 0.2
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating buy confidence: {e}")
            return 0.0
    
    def _calculate_sell_confidence(self, rsi: float, bb_position: float, 
                                 macd_histogram: float, volume: float, avg_volume: float) -> float:
        """Calculate confidence for sell signal"""
        try:
            confidence = 0.0
            
            # RSI component (stronger signal when more overbought)
            rsi_score = (rsi - self.parameters['rsi_overbought']) / (100 - self.parameters['rsi_overbought'])
            confidence += rsi_score * 0.3
            
            # Bollinger Bands component (stronger when closer to upper band)
            bb_score = bb_position
            confidence += bb_score * 0.3
            
            # MACD component
            macd_score = min(abs(macd_histogram) / 0.001, 1.0)  # Normalize
            confidence += macd_score * 0.2
            
            # Volume component
            volume_score = min((volume / avg_volume - 1) / 2, 1.0)
            confidence += volume_score * 0.2
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating sell confidence: {e}")
            return 0.0
    
    def calculate_position_size(self, signal: TradingSignal, balance: float, 
                              current_price: float, risk_per_trade: float) -> float:
        """Calculate position size for scalping"""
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
            
            # Scalping typically uses smaller position sizes for frequent trades
            scalping_multiplier = 0.5  # Use 50% of calculated size for scalping
            position_size *= scalping_multiplier
            
            # Ensure minimum position size for scalping
            min_position_value = balance * 0.01  # 1% of balance minimum
            min_position_size = min_position_value / current_price
            
            return max(position_size, min_position_size)
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0
    
    def is_suitable_for_market(self, indicators: Dict, market_condition: Dict) -> bool:
        """Check if current market conditions are suitable for scalping"""
        try:
            # Scalping works best in high volatility, sideways markets
            volatility = market_condition.get('volatility', 'medium')
            trend = market_condition.get('trend', 'sideways')
            
            # Check ATR for volatility
            atr = indicators.get('atr', pd.Series())
            if not atr.empty:
                recent_atr = atr.iloc[-10:].mean()
                atr_threshold = atr.quantile(0.3)  # Minimum volatility needed
                
                if recent_atr < atr_threshold:
                    return False
            
            # Scalping works best in sideways or weak trending markets
            suitable_conditions = ['sideways']
            if volatility == 'high':
                suitable_conditions.extend(['uptrend', 'downtrend'])
            
            return trend in suitable_conditions
            
        except Exception as e:
            logger.error(f"Error checking market suitability: {e}")
            return True  # Default to suitable if error occurs