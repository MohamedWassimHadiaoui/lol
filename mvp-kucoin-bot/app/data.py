from __future__ import annotations
import time
import logging
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional, Tuple

import requests
import pandas as pd

from .config import Config

logger = logging.getLogger(__name__)

FUTURES_BASE_URL = "https://api-futures.kucoin.com"


@dataclass
class BarsBuffer:
    maxlen: int
    data: Deque[Tuple[int, float, float, float, float, float]]

    @classmethod
    def create(cls, maxlen: int) -> "BarsBuffer":
        return cls(maxlen=maxlen, data=deque(maxlen=maxlen))

    def extend_from_rows(self, rows: List[List[float]]) -> None:
        # rows should be ascending by timestamp
        for r in rows:
            ts, o, h, l, c, v = r
            # enforce types
            self.data.append((int(ts), float(o), float(h), float(l), float(c), float(v)))

    def to_dataframe(self) -> pd.DataFrame:
        if not self.data:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])  # empty
        df = pd.DataFrame(list(self.data), columns=["ts", "open", "high", "low", "close", "volume"])
        df["dt"] = pd.to_datetime(df["ts"], unit="ms")
        return df

    def last_two_closes(self) -> Tuple[Optional[float], Optional[float]]:
        if len(self.data) < 2:
            return None, None
        return self.data[-1][4], self.data[-2][4]


def http_get(url: str, params: Optional[dict] = None, retries: int = 3, backoff: float = 0.5) -> Optional[dict]:
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            else:
                logger.warning("GET %s status=%s body=%s", url, resp.status_code, resp.text[:200])
        except requests.RequestException as e:
            logger.warning("GET error %s on %s", e, url)
        time.sleep(backoff * (attempt + 1))
    return None


def get_top_symbols(cfg: Config, top_n: int) -> List[str]:
    # Fetch active futures contracts, then filter by USDT margined
    url = f"{FUTURES_BASE_URL}/api/v1/contracts/active"
    data = http_get(url)
    if not data or "data" not in data:
        logger.warning("Falling back to default symbols due to API failure")
        return ["BTCUSDTM", "ETHUSDTM"][:top_n]

    contracts = data.get("data", [])
    usdt_contracts = []
    for c in contracts:
        try:
            # prefer USDT margined linear contracts
            settle = c.get("settleCurrency") or c.get("quoteCurrency")
            if str(settle).upper() != cfg.quote_asset:
                continue
            if c.get("status", "Open").lower() not in {"open", "trading", "tradable"}:
                continue
            usdt_contracts.append(c)
        except Exception:
            continue

    # Try get 24h volume per contract to rank
    ranked: List[Tuple[str, float]] = []
    for c in usdt_contracts:
        sym = c.get("symbol") or c.get("symbolName")
        if not sym:
            continue
        turl = f"{FUTURES_BASE_URL}/api/v1/ticker?symbol={sym}"
        tdata = http_get(turl)
        vol = 0.0
        if tdata and tdata.get("data"):
            td = tdata["data"]
            # volume in base or turnover in quote, prefer turnover
            vol = float(td.get("turnover", td.get("volValue", td.get("volume", 0.0)) or 0.0))
        ranked.append((sym, vol))
        # rate-limit a bit to be nice
        time.sleep(0.1)

    if ranked:
        ranked.sort(key=lambda x: x[1], reverse=True)
        symbols = [s for s, _ in ranked[:top_n]]
        return symbols

    # Fallback to first N
    symbols = [c.get("symbol") for c in usdt_contracts if c.get("symbol")][:top_n]
    if not symbols:
        symbols = ["BTCUSDTM", "ETHUSDTM"][:top_n]
    return symbols


class DataClient:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.buffers: Dict[str, BarsBuffer] = {}
        self._granularity = self._timeframe_to_granularity_seconds(cfg.timeframe)

    def ensure_symbol(self, symbol: str) -> None:
        if symbol not in self.buffers:
            self.buffers[symbol] = BarsBuffer.create(self.cfg.max_bars)

    def _timeframe_to_granularity_seconds(self, tf: str) -> int:
        mapping = {
            "1m": 60,
            "3m": 180,
            "5m": 300,
            "15m": 900,
            "30m": 1800,
            "1h": 3600,
        }
        return mapping.get(tf, 60)

    def fetch_ohlcv(self, symbol: str, limit: int = 300) -> Optional[List[List[float]]]:
        # KuCoin Futures klines. Requires from/to in milliseconds.
        end_ts_ms = int(time.time() * 1000)
        start_ts_ms = end_ts_ms - (self._granularity * 1000) * (limit + 5)
        url = f"{FUTURES_BASE_URL}/api/v1/kline/query"
        params = {
            "symbol": symbol,
            "granularity": self._granularity,
            "from": start_ts_ms,
            "to": end_ts_ms,
        }
        js = http_get(url, params=params)
        if not js or "data" not in js:
            logger.warning("Failed to fetch klines for %s", symbol)
            return None
        rows = js["data"]
        # API returns most-recent first sometimes; sort ascending by ts
        # Normalize to [ts_ms, open, high, low, close, volume]
        norm_rows: List[List[float]] = []
        for r in rows:
            # Futures API returns: [t, o, h, l, c, v, turnover]
            try:
                t_sec = int(r[0])
                norm_rows.append([
                    t_sec * 1000,
                    float(r[1]),
                    float(r[2]),
                    float(r[3]),
                    float(r[4]),
                    float(r[5]),
                ])
            except Exception:
                continue
        norm_rows.sort(key=lambda x: x[0])
        return norm_rows[-limit:]

    def update_symbol(self, symbol: str) -> Optional[pd.DataFrame]:
        self.ensure_symbol(symbol)
        rows = self.fetch_ohlcv(symbol, limit=self.cfg.max_bars)
        if rows:
            self.buffers[symbol] = BarsBuffer.create(self.cfg.max_bars)
            self.buffers[symbol].extend_from_rows(rows)
            return self.buffers[symbol].to_dataframe()
        return None

    def get_bars_df(self, symbol: str) -> pd.DataFrame:
        self.ensure_symbol(symbol)
        return self.buffers[symbol].to_dataframe()

    def get_last_close(self, symbol: str) -> Optional[float]:
        self.ensure_symbol(symbol)
        if not self.buffers[symbol].data:
            return None
        return self.buffers[symbol].data[-1][4]
