"""
Technical analysis indicators for trading strategies
"""
import pandas as pd
import numpy as np
import talib
from typing import Dict, Tuple, Optional
from loguru import logger


class TechnicalIndicators:
    """Technical analysis indicators calculator"""
    
    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index (RSI)"""
        try:
            return talib.RSI(data.values, timeperiod=period)
        except Exception as e:
            logger.error(f"Error calculating RSI: {e}")
            return pd.Series(index=data.index)
    
    @staticmethod
    def calculate_macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        try:
            macd_line, macd_signal, macd_histogram = talib.MACD(
                data.values, fastperiod=fast, slowperiod=slow, signalperiod=signal
            )
            
            return {
                'macd': pd.Series(macd_line, index=data.index),
                'signal': pd.Series(macd_signal, index=data.index),
                'histogram': pd.Series(macd_histogram, index=data.index)
            }
        except Exception as e:
            logger.error(f"Error calculating MACD: {e}")
            return {
                'macd': pd.Series(index=data.index),
                'signal': pd.Series(index=data.index),
                'histogram': pd.Series(index=data.index)
            }
    
    @staticmethod
    def calculate_bollinger_bands(data: pd.Series, period: int = 20, std_dev: float = 2) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands"""
        try:
            upper, middle, lower = talib.BBANDS(
                data.values, timeperiod=period, nbdevup=std_dev, nbdevdn=std_dev
            )
            
            return {
                'upper': pd.Series(upper, index=data.index),
                'middle': pd.Series(middle, index=data.index),
                'lower': pd.Series(lower, index=data.index)
            }
        except Exception as e:
            logger.error(f"Error calculating Bollinger Bands: {e}")
            return {
                'upper': pd.Series(index=data.index),
                'middle': pd.Series(index=data.index),
                'lower': pd.Series(index=data.index)
            }
    
    @staticmethod
    def calculate_ema(data: pd.Series, period: int) -> pd.Series:
        """Calculate Exponential Moving Average"""
        try:
            return talib.EMA(data.values, timeperiod=period)
        except Exception as e:
            logger.error(f"Error calculating EMA: {e}")
            return pd.Series(index=data.index)
    
    @staticmethod
    def calculate_sma(data: pd.Series, period: int) -> pd.Series:
        """Calculate Simple Moving Average"""
        try:
            return talib.SMA(data.values, timeperiod=period)
        except Exception as e:
            logger.error(f"Error calculating SMA: {e}")
            return pd.Series(index=data.index)
    
    @staticmethod
    def calculate_stochastic(high: pd.Series, low: pd.Series, close: pd.Series, 
                           k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        """Calculate Stochastic Oscillator"""
        try:
            slowk, slowd = talib.STOCH(
                high.values, low.values, close.values,
                fastk_period=k_period, slowk_period=3, slowk_matype=0,
                slowd_period=d_period, slowd_matype=0
            )
            
            return {
                'k': pd.Series(slowk, index=close.index),
                'd': pd.Series(slowd, index=close.index)
            }
        except Exception as e:
            logger.error(f"Error calculating Stochastic: {e}")
            return {
                'k': pd.Series(index=close.index),
                'd': pd.Series(index=close.index)
            }
    
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range (ATR)"""
        try:
            return talib.ATR(high.values, low.values, close.values, timeperiod=period)
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return pd.Series(index=close.index)
    
    @staticmethod
    def calculate_fibonacci_levels(high: float, low: float) -> Dict[str, float]:
        """Calculate Fibonacci retracement levels"""
        try:
            diff = high - low
            
            return {
                'level_0': high,
                'level_236': high - 0.236 * diff,
                'level_382': high - 0.382 * diff,
                'level_500': high - 0.500 * diff,
                'level_618': high - 0.618 * diff,
                'level_786': high - 0.786 * diff,
                'level_100': low
            }
        except Exception as e:
            logger.error(f"Error calculating Fibonacci levels: {e}")
            return {}
    
    @staticmethod
    def detect_support_resistance(data: pd.DataFrame, window: int = 20) -> Dict[str, float]:
        """Detect support and resistance levels"""
        try:
            # Calculate rolling max and min
            rolling_max = data['high'].rolling(window=window).max()
            rolling_min = data['low'].rolling(window=window).min()
            
            # Get recent levels
            recent_resistance = rolling_max.iloc[-window:].max()
            recent_support = rolling_min.iloc[-window:].min()
            
            return {
                'resistance': recent_resistance,
                'support': recent_support,
                'range': recent_resistance - recent_support
            }
        except Exception as e:
            logger.error(f"Error detecting support/resistance: {e}")
            return {'resistance': 0, 'support': 0, 'range': 0}
    
    @staticmethod
    def calculate_volume_profile(data: pd.DataFrame, bins: int = 20) -> Dict:
        """Calculate volume profile"""
        try:
            price_range = data['high'].max() - data['low'].min()
            bin_size = price_range / bins
            
            volume_profile = {}
            for i in range(bins):
                price_level = data['low'].min() + i * bin_size
                mask = (data['low'] <= price_level) & (data['high'] >= price_level)
                volume_at_level = data.loc[mask, 'volume'].sum()
                volume_profile[price_level] = volume_at_level
            
            # Find Point of Control (POC) - price level with highest volume
            poc_price = max(volume_profile, key=volume_profile.get)
            
            return {
                'profile': volume_profile,
                'poc': poc_price,
                'total_volume': data['volume'].sum()
            }
        except Exception as e:
            logger.error(f"Error calculating volume profile: {e}")
            return {'profile': {}, 'poc': 0, 'total_volume': 0}
    
    @staticmethod
    def calculate_momentum_indicators(data: pd.DataFrame) -> Dict:
        """Calculate various momentum indicators"""
        try:
            close = data['close']
            high = data['high']
            low = data['low']
            
            # Rate of Change
            roc = talib.ROC(close.values, timeperiod=10)
            
            # Commodity Channel Index
            cci = talib.CCI(high.values, low.values, close.values, timeperiod=14)
            
            # Williams %R
            willr = talib.WILLR(high.values, low.values, close.values, timeperiod=14)
            
            # Money Flow Index
            mfi = talib.MFI(high.values, low.values, close.values, data['volume'].values, timeperiod=14)
            
            return {
                'roc': pd.Series(roc, index=data.index),
                'cci': pd.Series(cci, index=data.index),
                'willr': pd.Series(willr, index=data.index),
                'mfi': pd.Series(mfi, index=data.index)
            }
        except Exception as e:
            logger.error(f"Error calculating momentum indicators: {e}")
            return {
                'roc': pd.Series(index=data.index),
                'cci': pd.Series(index=data.index),
                'willr': pd.Series(index=data.index),
                'mfi': pd.Series(index=data.index)
            }
    
    @classmethod
    def calculate_all_indicators(cls, data: pd.DataFrame) -> Dict:
        """Calculate all technical indicators for the given data"""
        try:
            close = data['close']
            high = data['high']
            low = data['low']
            
            indicators = {}
            
            # Trend indicators
            indicators['rsi'] = cls.calculate_rsi(close)
            indicators['macd'] = cls.calculate_macd(close)
            indicators['bb'] = cls.calculate_bollinger_bands(close)
            indicators['ema_12'] = cls.calculate_ema(close, 12)
            indicators['ema_26'] = cls.calculate_ema(close, 26)
            indicators['sma_20'] = cls.calculate_sma(close, 20)
            indicators['sma_50'] = cls.calculate_sma(close, 50)
            
            # Oscillators
            indicators['stoch'] = cls.calculate_stochastic(high, low, close)
            indicators['momentum'] = cls.calculate_momentum_indicators(data)
            
            # Volatility
            indicators['atr'] = cls.calculate_atr(high, low, close)
            
            # Support/Resistance
            indicators['sr_levels'] = cls.detect_support_resistance(data)
            
            # Fibonacci levels (using recent high/low)
            recent_high = high.tail(50).max()
            recent_low = low.tail(50).min()
            indicators['fibonacci'] = cls.calculate_fibonacci_levels(recent_high, recent_low)
            
            # Volume analysis
            indicators['volume_profile'] = cls.calculate_volume_profile(data)
            
            logger.debug("All technical indicators calculated successfully")
            return indicators
            
        except Exception as e:
            logger.error(f"Error calculating all indicators: {e}")
            return {}


class MarketConditionAnalyzer:
    """Analyze market conditions based on technical indicators"""
    
    @staticmethod
    def determine_trend(indicators: Dict) -> str:
        """Determine market trend based on indicators"""
        try:
            close_price = indicators.get('close', 0)
            ema_12 = indicators.get('ema_12', pd.Series()).iloc[-1] if not indicators.get('ema_12', pd.Series()).empty else 0
            ema_26 = indicators.get('ema_26', pd.Series()).iloc[-1] if not indicators.get('ema_26', pd.Series()).empty else 0
            sma_50 = indicators.get('sma_50', pd.Series()).iloc[-1] if not indicators.get('sma_50', pd.Series()).empty else 0
            
            macd_histogram = indicators.get('macd', {}).get('histogram', pd.Series())
            recent_macd = macd_histogram.iloc[-1] if not macd_histogram.empty else 0
            
            # Trend determination logic
            if ema_12 > ema_26 and close_price > sma_50 and recent_macd > 0:
                return 'uptrend'
            elif ema_12 < ema_26 and close_price < sma_50 and recent_macd < 0:
                return 'downtrend'
            else:
                return 'sideways'
                
        except Exception as e:
            logger.error(f"Error determining trend: {e}")
            return 'sideways'
    
    @staticmethod
    def determine_volatility(indicators: Dict) -> str:
        """Determine market volatility"""
        try:
            atr = indicators.get('atr', pd.Series())
            bb = indicators.get('bb', {})
            
            if atr.empty or not bb:
                return 'medium'
            
            recent_atr = atr.iloc[-10:].mean()
            bb_width = bb.get('upper', pd.Series()).iloc[-1] - bb.get('lower', pd.Series()).iloc[-1]
            
            # Simple volatility classification
            if recent_atr > atr.quantile(0.8) or bb_width > bb.get('upper', pd.Series()).quantile(0.8):
                return 'high'
            elif recent_atr < atr.quantile(0.2) or bb_width < bb.get('upper', pd.Series()).quantile(0.2):
                return 'low'
            else:
                return 'medium'
                
        except Exception as e:
            logger.error(f"Error determining volatility: {e}")
            return 'medium'
    
    @staticmethod
    def get_market_condition(indicators: Dict) -> Dict[str, str]:
        """Get overall market condition"""
        return {
            'trend': MarketConditionAnalyzer.determine_trend(indicators),
            'volatility': MarketConditionAnalyzer.determine_volatility(indicators)
        }