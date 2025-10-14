"""
Technical Indicators
Calculate various technical analysis indicators for trading strategies
"""

import numpy as np
import pandas as pd
from typing import Tuple, List


class TechnicalIndicators:
    """Calculate technical indicators for market analysis"""
    
    @staticmethod
    def calculate_rsi(data: pd.Series, period: int = 14) -> pd.Series:
        """
        Calculate Relative Strength Index (RSI)
        
        Args:
            data: Price series
            period: RSI period
            
        Returns:
            RSI values
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def calculate_macd(
        data: pd.Series,
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Moving Average Convergence Divergence (MACD)
        
        Args:
            data: Price series
            fast_period: Fast EMA period
            slow_period: Slow EMA period
            signal_period: Signal line period
            
        Returns:
            Tuple of (MACD line, Signal line, Histogram)
        """
        ema_fast = data.ewm(span=fast_period, adjust=False).mean()
        ema_slow = data.ewm(span=slow_period, adjust=False).mean()
        
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def calculate_bollinger_bands(
        data: pd.Series,
        period: int = 20,
        std_dev: float = 2.0
    ) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        Calculate Bollinger Bands
        
        Args:
            data: Price series
            period: Moving average period
            std_dev: Standard deviation multiplier
            
        Returns:
            Tuple of (Upper band, Middle band, Lower band)
        """
        middle_band = data.rolling(window=period).mean()
        std = data.rolling(window=period).std()
        
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)
        
        return upper_band, middle_band, lower_band
    
    @staticmethod
    def calculate_sma(data: pd.Series, period: int) -> pd.Series:
        """
        Calculate Simple Moving Average (SMA)
        
        Args:
            data: Price series
            period: SMA period
            
        Returns:
            SMA values
        """
        return data.rolling(window=period).mean()
    
    @staticmethod
    def calculate_ema(data: pd.Series, period: int) -> pd.Series:
        """
        Calculate Exponential Moving Average (EMA)
        
        Args:
            data: Price series
            period: EMA period
            
        Returns:
            EMA values
        """
        return data.ewm(span=period, adjust=False).mean()
    
    @staticmethod
    def calculate_atr(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        """
        Calculate Average True Range (ATR)
        
        Args:
            high: High price series
            low: Low price series
            close: Close price series
            period: ATR period
            
        Returns:
            ATR values
        """
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    @staticmethod
    def calculate_fibonacci_levels(
        high: float,
        low: float,
        levels: List[float] = [0.236, 0.382, 0.5, 0.618, 0.786]
    ) -> dict:
        """
        Calculate Fibonacci retracement levels
        
        Args:
            high: High price
            low: Low price
            levels: Fibonacci ratios
            
        Returns:
            Dictionary of Fibonacci levels
        """
        diff = high - low
        
        fib_levels = {
            'high': high,
            'low': low
        }
        
        for level in levels:
            fib_levels[f'fib_{level}'] = high - (diff * level)
        
        return fib_levels
    
    @staticmethod
    def calculate_support_resistance(
        data: pd.DataFrame,
        lookback: int = 20,
        num_levels: int = 3
    ) -> Tuple[List[float], List[float]]:
        """
        Calculate support and resistance levels
        
        Args:
            data: OHLCV DataFrame
            lookback: Lookback period
            num_levels: Number of levels to identify
            
        Returns:
            Tuple of (support_levels, resistance_levels)
        """
        highs = data['high'].rolling(window=lookback).max()
        lows = data['low'].rolling(window=lookback).min()
        
        # Find local maxima and minima
        resistance_levels = highs.dropna().nlargest(num_levels).tolist()
        support_levels = lows.dropna().nsmallest(num_levels).tolist()
        
        return support_levels, resistance_levels
    
    @staticmethod
    def calculate_volume_profile(
        data: pd.DataFrame,
        bins: int = 20
    ) -> pd.DataFrame:
        """
        Calculate volume profile
        
        Args:
            data: OHLCV DataFrame
            bins: Number of price bins
            
        Returns:
            Volume profile DataFrame
        """
        price_range = data['close'].max() - data['close'].min()
        bin_size = price_range / bins
        
        data['price_bin'] = ((data['close'] - data['close'].min()) / bin_size).astype(int)
        volume_profile = data.groupby('price_bin')['volume'].sum()
        
        return volume_profile
    
    @staticmethod
    def detect_trend(data: pd.Series, period: int = 50) -> str:
        """
        Detect current market trend
        
        Args:
            data: Price series
            period: Lookback period
            
        Returns:
            'uptrend', 'downtrend', or 'sideways'
        """
        sma = TechnicalIndicators.calculate_sma(data, period)
        
        if len(data) < period:
            return 'sideways'
        
        current_price = data.iloc[-1]
        sma_value = sma.iloc[-1]
        
        # Calculate slope of SMA
        sma_slope = (sma.iloc[-1] - sma.iloc[-period]) / period
        
        if current_price > sma_value and sma_slope > 0:
            return 'uptrend'
        elif current_price < sma_value and sma_slope < 0:
            return 'downtrend'
        else:
            return 'sideways'
    
    @staticmethod
    def calculate_volatility(data: pd.Series, period: int = 20) -> float:
        """
        Calculate price volatility (standard deviation)
        
        Args:
            data: Price series
            period: Lookback period
            
        Returns:
            Volatility value
        """
        returns = data.pct_change()
        volatility = returns.rolling(window=period).std().iloc[-1]
        
        return volatility if not pd.isna(volatility) else 0.0
    
    @staticmethod
    def add_all_indicators(data: pd.DataFrame, config: dict) -> pd.DataFrame:
        """
        Add all technical indicators to DataFrame
        
        Args:
            data: OHLCV DataFrame
            config: Configuration dictionary with indicator parameters
            
        Returns:
            DataFrame with all indicators
        """
        df = data.copy()
        
        # RSI
        if 'rsi' in config:
            rsi_period = config['rsi'].get('period', 14)
            df['rsi'] = TechnicalIndicators.calculate_rsi(df['close'], rsi_period)
        
        # MACD
        if 'macd' in config:
            macd_config = config['macd']
            macd_line, signal_line, histogram = TechnicalIndicators.calculate_macd(
                df['close'],
                macd_config.get('fast_period', 12),
                macd_config.get('slow_period', 26),
                macd_config.get('signal_period', 9)
            )
            df['macd'] = macd_line
            df['macd_signal'] = signal_line
            df['macd_histogram'] = histogram
        
        # Bollinger Bands
        if 'bollinger_bands' in config:
            bb_config = config['bollinger_bands']
            upper, middle, lower = TechnicalIndicators.calculate_bollinger_bands(
                df['close'],
                bb_config.get('period', 20),
                bb_config.get('std_dev', 2)
            )
            df['bb_upper'] = upper
            df['bb_middle'] = middle
            df['bb_lower'] = lower
        
        # SMA
        if 'sma' in config:
            for period in config['sma'].get('periods', [20, 50, 200]):
                df[f'sma_{period}'] = TechnicalIndicators.calculate_sma(df['close'], period)
        
        # EMA
        if 'ema' in config:
            for period in config['ema'].get('periods', [9, 21, 55]):
                df[f'ema_{period}'] = TechnicalIndicators.calculate_ema(df['close'], period)
        
        # ATR
        df['atr'] = TechnicalIndicators.calculate_atr(df['high'], df['low'], df['close'])
        
        return df
