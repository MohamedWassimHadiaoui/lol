"""
Data fetching: top symbols and OHLCV candles
"""
import time
import requests
from collections import deque
from typing import List, Dict, Optional
from app import config

# Global cache for OHLCV data (symbol -> deque of bars)
ohlcv_cache: Dict[str, deque] = {}


def get_top_symbols(top_n: int = None) -> List[str]:
    """
    Fetch top N USDT-margined futures symbols from KuCoin.
    Returns list of symbol names sorted by volume/OI if available.
    """
    if top_n is None:
        top_n = config.TOP_N
    
    url = f"{config.KUCOIN_FUTURES_BASE_URL}/api/v1/contracts/active"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("code") != "200000":
            print(f"⚠️  API error: {data.get('msg', 'Unknown error')}")
            return []
        
        contracts = data.get("data", [])
        
        # Filter for USDT-margined futures
        usdt_contracts = [
            c for c in contracts 
            if c.get("quoteCurrency") == config.QUOTE_ASSET or 
               c.get("symbol", "").endswith(config.QUOTE_ASSET)
        ]
        
        # Sort by volume if available
        usdt_contracts.sort(
            key=lambda x: float(x.get("volumeOf24h", 0) or 0), 
            reverse=True
        )
        
        symbols = [c["symbol"] for c in usdt_contracts[:top_n]]
        
        print(f"📊 Found {len(symbols)} top {config.QUOTE_ASSET} futures symbols")
        return symbols
        
    except Exception as e:
        print(f"❌ Error fetching symbols: {e}")
        # Fallback to some common symbols
        fallback = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "ADAUSDT"]
        print(f"Using fallback symbols: {fallback[:top_n]}")
        return fallback[:top_n]


def fetch_ohlcv(symbol: str, limit: int = None) -> List[List]:
    """
    Fetch OHLCV candles for a symbol.
    Returns list of [timestamp, open, high, low, close, volume]
    
    Uses KuCoin Futures API with retry/backoff.
    """
    if limit is None:
        limit = config.MAX_BARS
    
    url = f"{config.KUCOIN_FUTURES_BASE_URL}/api/v1/kline/query"
    
    # Convert timeframe to granularity (minutes)
    timeframe_map = {
        "1m": 1,
        "3m": 3,
        "5m": 5,
        "15m": 15,
        "30m": 30,
        "1h": 60,
        "2h": 120,
        "4h": 240,
        "8h": 480,
        "12h": 720,
        "1d": 1440
    }
    granularity = timeframe_map.get(config.TIMEFRAME, 1)
    
    params = {
        "symbol": symbol,
        "granularity": granularity,
        "from": int(time.time() - limit * granularity * 60) * 1000,  # milliseconds
        "to": int(time.time()) * 1000
    }
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") != "200000":
                print(f"⚠️  API error for {symbol}: {data.get('msg', 'Unknown')}")
                time.sleep(0.5 * (attempt + 1))
                continue
            
            candles = data.get("data", [])
            
            # KuCoin returns: [timestamp, open, high, low, close, volume]
            # Convert to our format: [ts, o, h, l, c, v]
            bars = []
            for candle in candles:
                bars.append([
                    int(candle[0]),  # timestamp
                    float(candle[1]),  # open
                    float(candle[2]),  # high
                    float(candle[3]),  # low
                    float(candle[4]),  # close
                    float(candle[5])   # volume
                ])
            
            # Sort by timestamp ascending
            bars.sort(key=lambda x: x[0])
            
            # Update cache
            if symbol not in ohlcv_cache:
                ohlcv_cache[symbol] = deque(maxlen=config.MAX_BARS)
            
            # Clear and repopulate cache
            ohlcv_cache[symbol].clear()
            for bar in bars:
                ohlcv_cache[symbol].append(bar)
            
            return bars
            
        except Exception as e:
            print(f"⚠️  Error fetching OHLCV for {symbol} (attempt {attempt+1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
            else:
                return []
    
    return []


def get_latest_bar(symbol: str) -> Optional[List]:
    """Get the most recent bar from cache"""
    if symbol in ohlcv_cache and len(ohlcv_cache[symbol]) > 0:
        return list(ohlcv_cache[symbol][-1])
    return None


def get_bars(symbol: str, count: int = None) -> List[List]:
    """Get last N bars from cache"""
    if symbol not in ohlcv_cache:
        return []
    
    if count is None:
        return list(ohlcv_cache[symbol])
    
    bars = list(ohlcv_cache[symbol])
    return bars[-count:] if len(bars) >= count else bars


def update_latest_bar(symbol: str):
    """
    Update the latest bar for a symbol (for real-time updates).
    In MVP, we just refetch the last few bars.
    """
    try:
        bars = fetch_ohlcv(symbol, limit=10)
        if bars and len(bars) > 0:
            # The cache is already updated by fetch_ohlcv
            pass
    except Exception as e:
        print(f"⚠️  Error updating {symbol}: {e}")
