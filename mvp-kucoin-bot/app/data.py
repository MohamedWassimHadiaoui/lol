"""
Data fetching and management for KuCoin Futures
"""
import requests
import time
import pandas as pd
from collections import deque
from typing import List, Dict, Optional
from . import config

class DataManager:
    def __init__(self):
        self.symbol_data = {}  # symbol -> deque of bars
        self.session = requests.Session()
        
    def get_top_symbols(self, top_n: int = None) -> List[str]:
        """Fetch top N USDT-margined futures symbols by volume"""
        if top_n is None:
            top_n = config.TOP_N
            
        try:
            url = f"{config.KUCOIN_BASE_URL}/api/v1/contracts/active"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            contracts = response.json().get('data', [])
            
            # Filter USDT-margined futures
            usdt_contracts = [
                contract for contract in contracts 
                if contract.get('quoteCurrency') == config.QUOTE_ASSET and 
                contract.get('status') == 'Open'
            ]
            
            # Sort by volume if available, otherwise take first N
            if usdt_contracts:
                # Try to get 24hr stats for volume sorting
                try:
                    stats_url = f"{config.KUCOIN_BASE_URL}/api/v1/contracts/stats"
                    stats_response = self.session.get(stats_url, timeout=10)
                    if stats_response.status_code == 200:
                        stats_data = stats_response.json().get('data', [])
                        stats_dict = {stat['symbol']: float(stat.get('turnoverOf24h', 0)) for stat in stats_data}
                        
                        # Sort by volume
                        usdt_contracts.sort(
                            key=lambda x: stats_dict.get(x['symbol'], 0), 
                            reverse=True
                        )
                except Exception as e:
                    print(f"Warning: Could not fetch volume stats: {e}")
            
            symbols = [contract['symbol'] for contract in usdt_contracts[:top_n]]
            
            if not symbols:
                # Fallback to some common symbols
                symbols = ['XBTUSDTM', 'ETHUSDTM', 'ADAUSDTM', 'DOTUSDTM', 'LINKUSDTM'][:top_n]
                print(f"Warning: Using fallback symbols: {symbols}")
            
            print(f"Selected top {len(symbols)} symbols: {symbols}")
            return symbols
            
        except Exception as e:
            print(f"Error fetching symbols: {e}")
            # Return fallback symbols
            fallback = ['XBTUSDTM', 'ETHUSDTM', 'ADAUSDTM', 'DOTUSDTM', 'LINKUSDTM'][:top_n]
            print(f"Using fallback symbols: {fallback}")
            return fallback
    
    def fetch_ohlcv(self, symbol: str, limit: int = None) -> List[List]:
        """
        Fetch OHLCV data for a symbol
        Returns list of [timestamp, open, high, low, close, volume]
        """
        if limit is None:
            limit = config.MAX_BARS
            
        try:
            # KuCoin uses granularity in minutes
            granularity_map = {
                '1m': 1,
                '5m': 5,
                '15m': 15,
                '30m': 30,
                '1h': 60,
                '4h': 240,
                '1d': 1440
            }
            
            granularity = granularity_map.get(config.TIMEFRAME, 1)
            
            url = f"{config.KUCOIN_BASE_URL}/api/v1/kline/query"
            params = {
                'symbol': symbol,
                'granularity': granularity,
                'from': int(time.time() - limit * granularity * 60) * 1000,  # Convert to milliseconds
                'to': int(time.time()) * 1000
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json().get('data', [])
            
            if not data:
                print(f"Warning: No data received for {symbol}")
                return []
            
            # KuCoin returns [timestamp, open, close, high, low, volume]
            # We need [timestamp, open, high, low, close, volume]
            bars = []
            for bar in data:
                if len(bar) >= 6:
                    timestamp = int(bar[0]) // 1000  # Convert to seconds
                    open_price = float(bar[1])
                    close_price = float(bar[2])
                    high_price = float(bar[3])
                    low_price = float(bar[4])
                    volume = float(bar[5])
                    
                    bars.append([timestamp, open_price, high_price, low_price, close_price, volume])
            
            # Sort by timestamp (oldest first)
            bars.sort(key=lambda x: x[0])
            
            return bars
            
        except Exception as e:
            print(f"Error fetching OHLCV for {symbol}: {e}")
            return []
    
    def update_symbol_data(self, symbol: str) -> bool:
        """Update data for a symbol, maintaining rolling buffer"""
        try:
            # Initialize deque if not exists
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = deque(maxlen=config.MAX_BARS)
                # Initial fetch
                bars = self.fetch_ohlcv(symbol, config.MAX_BARS)
                self.symbol_data[symbol].extend(bars)
                print(f"Initialized {symbol} with {len(bars)} bars")
                return len(bars) > 0
            else:
                # Fetch only recent bars
                recent_bars = self.fetch_ohlcv(symbol, 5)  # Get last 5 bars
                if recent_bars:
                    # Add only new bars (avoid duplicates)
                    existing_timestamps = {bar[0] for bar in list(self.symbol_data[symbol])[-10:]}
                    new_bars = [bar for bar in recent_bars if bar[0] not in existing_timestamps]
                    
                    for bar in new_bars:
                        self.symbol_data[symbol].append(bar)
                    
                    if new_bars:
                        print(f"Added {len(new_bars)} new bars for {symbol}")
                    
                return True
                
        except Exception as e:
            print(f"Error updating data for {symbol}: {e}")
            return False
    
    def get_bars(self, symbol: str, count: int = None) -> List[List]:
        """Get last N bars for a symbol"""
        if symbol not in self.symbol_data:
            return []
        
        bars = list(self.symbol_data[symbol])
        if count is None:
            return bars
        return bars[-count:] if len(bars) >= count else bars
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """Get latest close price for a symbol"""
        bars = self.get_bars(symbol, 1)
        if bars:
            return bars[-1][4]  # close price
        return None
    
    def prime_all_symbols(self, symbols: List[str]):
        """Initialize data for all symbols"""
        print(f"Priming data for {len(symbols)} symbols...")
        for i, symbol in enumerate(symbols):
            print(f"Priming {symbol} ({i+1}/{len(symbols)})")
            self.update_symbol_data(symbol)
            time.sleep(0.2)  # Rate limiting
        print("Data priming completed")

# Global instance
data_manager = DataManager()