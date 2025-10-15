"""Data fetching and symbol management for KuCoin Futures."""

import time
import requests
import pandas as pd
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

class DataManager:
    """Manages data fetching and symbol selection for KuCoin Futures."""
    
    def __init__(self, config):
        self.config = config
        self.base_url = config.KUCOIN_BASE_URL
        self.symbols = []
        self.bars = defaultdict(list)  # symbol -> list of [timestamp, open, high, low, close, volume]
        self.last_fetch_time = defaultdict(float)
        self.min_fetch_interval = 0.2  # Minimum seconds between fetches
        
    def get_top_symbols(self, top_n: int) -> List[str]:
        """Fetch top N USDT-margined futures symbols by volume."""
        try:
            # Get all active contracts
            url = f"{self.base_url}/api/v1/contracts/active"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            contracts = response.json()['data']
            
            # Filter for USDT-margined contracts
            usdt_contracts = [
                contract for contract in contracts 
                if contract.get('quoteCurrency') == self.config.QUOTE_ASSET
            ]
            
            # Sort by volume (if available) or by symbol name
            usdt_contracts.sort(
                key=lambda x: float(x.get('volumeOf24h', 0)), 
                reverse=True
            )
            
            # Extract symbol names
            symbols = [contract['symbol'] for contract in usdt_contracts[:top_n]]
            
            logger.info(f"Selected top {len(symbols)} symbols: {symbols}")
            return symbols
            
        except Exception as e:
            logger.error(f"Error fetching symbols: {e}")
            # Fallback to some popular symbols
            fallback_symbols = [
                'BTCUSDTM', 'ETHUSDTM', 'ADAUSDTM', 'DOTUSDTM', 'LINKUSDTM',
                'LTCUSDTM', 'BCHUSDTM', 'XRPUSDTM', 'EOSUSDTM', 'TRXUSDTM'
            ]
            return fallback_symbols[:top_n]
    
    def fetch_ohlcv(self, symbol: str) -> Optional[List]:
        """Fetch OHLCV data for a symbol."""
        current_time = time.time()
        
        # Rate limiting
        if current_time - self.last_fetch_time[symbol] < self.min_fetch_interval:
            return None
            
        try:
            # Get klines data
            url = f"{self.base_url}/api/v1/kline/query"
            params = {
                'symbol': symbol,
                'granularity': 60,  # 1 minute in seconds
                'limit': 300  # Get last 300 bars
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()['data']
            
            if not data:
                return None
                
            # Convert to our format: [timestamp, open, high, low, close, volume]
            bars = []
            for kline in data:
                bars.append([
                    int(kline[0]),      # timestamp
                    float(kline[1]),    # open
                    float(kline[2]),    # high
                    float(kline[3]),    # low
                    float(kline[4]),    # close
                    float(kline[5])     # volume
                ])
            
            # Update bars buffer (keep only last MAX_BARS)
            self.bars[symbol] = bars[-self.config.MAX_BARS:]
            self.last_fetch_time[symbol] = current_time
            
            return self.bars[symbol]
            
        except Exception as e:
            logger.error(f"Error fetching OHLCV for {symbol}: {e}")
            return None
    
    def get_latest_bars(self, symbol: str, count: int = 1) -> List:
        """Get the latest N bars for a symbol."""
        if symbol not in self.bars or len(self.bars[symbol]) == 0:
            return []
        return self.bars[symbol][-count:]
    
    def get_all_bars(self, symbol: str) -> List:
        """Get all available bars for a symbol."""
        return self.bars.get(symbol, [])
    
    def update_symbols(self, symbols: List[str]):
        """Update the list of symbols to track."""
        self.symbols = symbols
        # Initialize empty bars for new symbols
        for symbol in symbols:
            if symbol not in self.bars:
                self.bars[symbol] = []
    
    def get_price(self, symbol: str) -> Optional[float]:
        """Get the latest close price for a symbol."""
        latest_bars = self.get_latest_bars(symbol, 1)
        if latest_bars:
            return latest_bars[0][4]  # close price
        return None
    
    def calculate_returns(self, symbol: str, periods: int = 1) -> Optional[float]:
        """Calculate return over N periods."""
        bars = self.get_latest_bars(symbol, periods + 1)
        if len(bars) < periods + 1:
            return None
        
        current_price = bars[-1][4]  # latest close
        past_price = bars[-(periods + 1)][4]  # price N periods ago
        
        return (current_price / past_price) - 1
    
    def is_market_open(self, symbol: str) -> bool:
        """Check if market is open for trading (simplified)."""
        # For futures, assume always open
        return True