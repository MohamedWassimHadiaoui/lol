from __future__ import annotations

import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands


def ensure_ohlcv_df(df: pd.DataFrame) -> pd.DataFrame:
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"OHLCV DataFrame missing columns: {missing}")
    return df.sort_values("timestamp").reset_index(drop=True)


def add_rsi(df: pd.DataFrame, period: int = 14, column: str = "close", out_col: str = "rsi") -> pd.DataFrame:
    df = ensure_ohlcv_df(df)
    rsi = RSIIndicator(close=df[column], window=period).rsi()
    df[out_col] = rsi
    return df


def add_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
    column: str = "close",
    out_prefix: str = "macd",
) -> pd.DataFrame:
    df = ensure_ohlcv_df(df)
    macd = MACD(close=df[column], window_fast=fast, window_slow=slow, window_sign=signal)
    df[f"{out_prefix}_line"] = macd.macd()
    df[f"{out_prefix}_signal"] = macd.macd_signal()
    df[f"{out_prefix}_hist"] = macd.macd_diff()
    return df


def add_bbands(
    df: pd.DataFrame,
    period: int = 20,
    num_std: float = 2.0,
    column: str = "close",
    out_prefix: str = "bb",
) -> pd.DataFrame:
    df = ensure_ohlcv_df(df)
    bb = BollingerBands(close=df[column], window=period, window_dev=num_std)
    df[f"{out_prefix}_high"] = bb.bollinger_hband()
    df[f"{out_prefix}_mid"] = bb.bollinger_mavg()
    df[f"{out_prefix}_low"] = bb.bollinger_lband()
    df[f"{out_prefix}_pctb"] = bb.bollinger_pband()
    df[f"{out_prefix}_width"] = bb.bollinger_wband()
    return df
