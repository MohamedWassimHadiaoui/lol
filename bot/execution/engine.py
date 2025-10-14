from __future__ import annotations

from dataclasses import dataclass

import ccxt
import numpy as np
import pandas as pd

from ..data.market import fetch_ohlcv
from ..data.indicators import compute_indicators
from ..strategies.selector import default_selector
from ..risk.position import PositionSizer
from ..exchange.broker import Broker, CcxtBroker, SimplePaperBroker
from ..risk.management import RiskManager, RiskParams


@dataclass
class ExecutionConfig:
    symbol: str
    timeframe: str
    base_ccy: str
    leverage: int
    risk_per_trade: float
    paper: bool = True


class ExecutionEngine:
    def __init__(self, exchange: ccxt.Exchange, config: ExecutionConfig):
        self.exchange = exchange
        self.cfg = config
        self.selector = default_selector()
        self.sizer = PositionSizer(balance=1000.0, risk_per_trade=self.cfg.risk_per_trade)
        self.risk = RiskManager(balance=self.sizer.balance, params=RiskParams(max_risk_per_trade=self.cfg.risk_per_trade))
        self.broker: Broker = (
            SimplePaperBroker() if self.cfg.paper else CcxtBroker(exchange=self.exchange, leverage=self.cfg.leverage)
        )

    def step(self) -> dict:
        # Refresh sizer balance from broker if available
        bal = self.broker.get_balance(self.cfg.base_ccy)
        if isinstance(bal, (int, float)) and bal > 0:
            self.sizer.balance = float(bal)

        df = fetch_ohlcv(self.exchange, self.cfg.symbol, self.cfg.timeframe, limit=200)
        df = compute_indicators(df)
        signal = self.selector.run(df)
        last = df.iloc[-1]

        # naive stop/target: BB bands
        if signal.action == "buy":
            stop_band = float(last["bb_low"]) if not np.isnan(last["bb_low"]) else float(last["close"]) * 0.99
            stop_loss = self.risk.initial_stop(entry=float(last["close"]), band_price=stop_band, side="buy")
            size = self.sizer.compute_position_size(entry=float(last["close"]), stop_loss=stop_loss, leverage=self.cfg.leverage)
            if size > 0:
                res = self.broker.place_market(self.cfg.symbol, "buy", size, price=float(last["close"]))
                take = self.risk.take_profit(entry=float(last["close"]), stop=stop_loss, side="buy")
                order = {"side": res.side, "size": size, "stop": stop_loss, "take": take, "price": res.price}
            else:
                order = {"side": "hold", "size": 0}
        elif signal.action == "sell":
            stop_band = float(last["bb_high"]) if not np.isnan(last["bb_high"]) else float(last["close"]) * 1.01
            stop_loss = self.risk.initial_stop(entry=float(last["close"]), band_price=stop_band, side="sell")
            size = self.sizer.compute_position_size(entry=float(last["close"]), stop_loss=stop_loss, leverage=self.cfg.leverage)
            if size > 0:
                res = self.broker.place_market(self.cfg.symbol, "sell", size, price=float(last["close"]))
                take = self.risk.take_profit(entry=float(last["close"]), stop=stop_loss, side="sell")
                order = {"side": res.side, "size": size, "stop": stop_loss, "take": take, "price": res.price}
            else:
                order = {"side": "hold", "size": 0}
        else:
            order = {"side": "hold", "size": 0}

        return {"signal": signal.action, "confidence": signal.confidence, "order": order}
