import time
import math
import threading
from collections import deque
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests

from .config import Config


FUTURES_BASE_URL = "https://api-futures.kucoin.com"


class DataManager:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.lock = threading.Lock()
        # symbol -> dict of deques for ohlcv
        self.buffers: Dict[str, Dict[str, deque]] = {}
        self.symbols: List[str] = []

    def _retry(self, func, *args, retries: int = 3, backoff: float = 0.5, **kwargs):
        last_exc = None
        for attempt in range(retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exc = e
                time.sleep(backoff * (2 ** attempt))
        if last_exc:
            raise last_exc

    def get_top_symbols(self, top_n: Optional[int] = None) -> List[str]:
        top_n = top_n or self.config.top_n
        url = f"{FUTURES_BASE_URL}/api/v1/contracts/active"

        def _do():
            resp = self.session.get(url, timeout=10)
            resp.raise_for_status()
            return resp.json()

        data = self._retry(_do)
        items = data.get("data", [])

        filtered: List[Tuple[str, float]] = []
        for item in items:
            try:
                symbol = item.get("symbol") or item.get("symbolName")
                quote = item.get("quoteCurrency") or item.get("quoteSymbol") or ""
                is_active = item.get("isActive", True)
                if not symbol or quote != self.config.quote_asset or not is_active:
                    continue
                # Prefer turnover/volume fields; fallback to 0
                vol = 0.0
                for key in ("turnoverOf24h", "volumeOf24h", "volume"):  # best-effort
                    v = item.get(key)
                    if v is not None:
                        try:
                            vol = float(v)
                            break
                        except Exception:
                            pass
                filtered.append((symbol, vol))
            except Exception:
                continue

        if not filtered:
            # Fallback: first top_n of raw symbols that match quote asset
            fallback = [it.get("symbol") for it in items if (it.get("quoteCurrency") or it.get("quoteSymbol")) == self.config.quote_asset]
            return fallback[:top_n]

        filtered.sort(key=lambda x: x[1], reverse=True)
        symbols = [s for s, _ in filtered[:top_n]]
        with self.lock:
            self.symbols = symbols
        return symbols

    def _init_buffer(self, symbol: str):
        with self.lock:
            if symbol not in self.buffers:
                self.buffers[symbol] = {
                    "ts": deque(maxlen=self.config.max_bars),
                    "open": deque(maxlen=self.config.max_bars),
                    "high": deque(maxlen=self.config.max_bars),
                    "low": deque(maxlen=self.config.max_bars),
                    "close": deque(maxlen=self.config.max_bars),
                    "volume": deque(maxlen=self.config.max_bars),
                }

    def fetch_ohlcv(self, symbol: str) -> List[List[float]]:
        # KuCoin Futures Kline: /api/v1/kline/query?symbol=&granularity=&from=&to=
        now = int(time.time())
        lookback_sec = self.config.max_bars * 60 * 2  # generous range
        params = {
            "symbol": symbol,
            "granularity": 1,  # 1 minute
            "from": now - lookback_sec,
            "to": now,
        }
        url = f"{FUTURES_BASE_URL}/api/v1/kline/query"

        def _do():
            resp = self.session.get(url, params=params, timeout=10)
            resp.raise_for_status()
            return resp.json()

        data = self._retry(_do)
        raw = data.get("data", [])
        # Each item: [time, open, close, high, low, volume, turnover]
        rows = []
        for it in raw:
            try:
                ts = int(it[0])  # in ms? docs: seconds. Normalize to seconds
                if ts > 1e12:
                    ts = ts // 1000
                open_ = float(it[1])
                close_ = float(it[2])
                high_ = float(it[3])
                low_ = float(it[4])
                volume_ = float(it[5])
                rows.append([ts, open_, high_, low_, close_, volume_])
            except Exception:
                continue
        rows.sort(key=lambda r: r[0])
        return rows[-self.config.max_bars :]

    def prime_buffers(self, symbols: List[str]):
        for sym in symbols:
            self._init_buffer(sym)
            rows = self.fetch_ohlcv(sym)
            with self.lock:
                buf = self.buffers[sym]
                for ts, o, h, l, c, v in rows:
                    buf["ts"].append(ts)
                    buf["open"].append(o)
                    buf["high"].append(h)
                    buf["low"].append(l)
                    buf["close"].append(c)
                    buf["volume"].append(v)
            time.sleep(0.2)

    def update_symbol(self, symbol: str):
        # Fetch latest few bars and append deltas
        rows = self.fetch_ohlcv(symbol)
        if not rows:
            return
        self._init_buffer(symbol)
        with self.lock:
            buf = self.buffers[symbol]
            last_ts = buf["ts"][-1] if len(buf["ts"]) > 0 else None
            for ts, o, h, l, c, v in rows:
                if last_ts is None or ts > last_ts:
                    buf["ts"].append(ts)
                    buf["open"].append(o)
                    buf["high"].append(h)
                    buf["low"].append(l)
                    buf["close"].append(c)
                    buf["volume"].append(v)
            # ensure maxlen enforced by deque

    def get_bars_df(self, symbol: str) -> Optional[pd.DataFrame]:
        with self.lock:
            buf = self.buffers.get(symbol)
            if not buf or len(buf["ts"]) == 0:
                return None
            df = pd.DataFrame({
                "ts": list(buf["ts"]),
                "open": list(buf["open"]),
                "high": list(buf["high"]),
                "low": list(buf["low"]),
                "close": list(buf["close"]),
                "volume": list(buf["volume"]),
            })
        return df
