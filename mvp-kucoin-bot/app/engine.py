from __future__ import annotations
import time
import os
import csv
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import numpy as np

from .config import Config
from .data import DataClient
from .strategies import ScalpingMA, Breakout20, RSIReversal
from .risk import RiskManager
from .broker import PaperBroker, LiveBroker, get_broker
from .rl import DQNAgent


@dataclass
class Trade:
    ts: int
    symbol: str
    side: str
    size: int
    entry: float
    exit: float
    pnl: float


@dataclass
class Engine:
    cfg: Config
    data: DataClient
    risk: RiskManager
    broker: PaperBroker | LiveBroker
    agent: DQNAgent

    open_positions: Dict[str, dict] = field(default_factory=dict)
    trade_log: List[Trade] = field(default_factory=list)

    def _record_trade(self, trade: Trade) -> None:
        self.trade_log.append(trade)
        try:
            os.makedirs("./storage", exist_ok=True)
            file_path = os.path.join("./storage", "trades.csv")
            file_exists = os.path.exists(file_path)
            with open(file_path, mode="a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["ts", "symbol", "side", "size", "entry", "exit", "pnl"])
                writer.writerow([trade.ts, trade.symbol, trade.side, trade.size, trade.entry, trade.exit, trade.pnl])
        except Exception:
            # Do not fail engine on CSV issues
            pass

    def build_state(self, symbol: str) -> np.ndarray:
        df = self.data.get_bars_df(symbol)
        if df is None or len(df) < 2:
            return np.zeros(5, dtype=np.float32)
        # last return
        ret = float(df["close"].iloc[-1] / df["close"].iloc[-2] - 1)

        # strategy signals
        s1 = ScalpingMA().generate_signal(df)
        s2 = Breakout20().generate_signal(df)
        s3 = RSIReversal().generate_signal(df)
        f1 = 1.0 if s1 else 0.0
        f2 = 1.0 if s2 else 0.0
        f3 = 1.0 if s3 else 0.0

        # position flag
        pos = self.broker.get_position(symbol) if hasattr(self.broker, "get_position") else None
        pos_flag = 0.0
        if pos and getattr(pos, "size", 0) > 0:
            pos_flag = 1.0 if pos.side == "BUY" else -1.0

        return np.array([ret, f1, f2, f3, pos_flag], dtype=np.float32)

    def tick_symbol(self, symbol: str) -> None:
        df = self.data.update_symbol(symbol)
        if df is None or len(df) < 2:
            return
        last_price = float(df["close"].iloc[-1])

        # run strategies to form consensus-like flags (already used in state)
        s1 = ScalpingMA().generate_signal(df)
        s2 = Breakout20().generate_signal(df)
        s3 = RSIReversal().generate_signal(df)
        signals = {"ScalpingMA": s1, "Breakout20": s2, "RSIReversal": s3}

        state = self.build_state(symbol)
        action = self.agent.act(state)  # 0=HOLD,1=BUY,2=SELL

        pos = self.broker.get_position(symbol) if hasattr(self.broker, "get_position") else None
        current_side = pos.side if pos and pos.size > 0 else None

        # interpret action
        desired_side = None
        if action == 1:
            desired_side = "BUY"
        elif action == 2:
            desired_side = "SELL"

        reward = 0.0

        # Open or close
        if desired_side and current_side is None:
            # opening a position
            # choose a stop based on config SL% distance
            if desired_side == "BUY":
                stop = last_price * (1 - float(self.cfg.stop_loss_pct))
            else:
                stop = last_price * (1 + float(self.cfg.stop_loss_pct))
            size = self.risk.position_size(self.broker.get_equity(), last_price, stop)
            if size >= 1:
                pos = self.broker.place_market_order(symbol, desired_side, size, last_price) if hasattr(self.broker, "place_market_order") else None
                sl, tp = self.risk.sl_tp(last_price, desired_side)
                if pos:
                    pos.sl, pos.tp = sl, tp
        elif desired_side and current_side and desired_side != current_side:
            # close existing if opposite signal
            pnl = self.broker.close_position(symbol, last_price) if hasattr(self.broker, "close_position") else 0.0
            if pnl is not None:
                reward = float(np.sign(pnl))
                self._record_trade(Trade(
                    ts=int(time.time()*1000), symbol=symbol, side=current_side, size=getattr(pos, "size", 0), entry=getattr(pos, "entry_price", last_price), exit=last_price, pnl=pnl
                ))

        # manage open position
        pos = self.broker.get_position(symbol) if hasattr(self.broker, "get_position") else None
        if pos and pos.size > 0:
            upl = self.broker.update_unrealized(symbol, last_price)
            # Optional trailing stop adjustment
            if getattr(self.cfg, "trailing_stop", False):
                if pos.side == "BUY":
                    new_sl = self.risk.trailing_stop_price(highest=pos.highest, lowest=pos.lowest, side=pos.side)
                    if pos.sl is None or new_sl > pos.sl:
                        pos.sl = new_sl
                else:
                    new_sl = self.risk.trailing_stop_price(highest=pos.highest, lowest=pos.lowest, side=pos.side)
                    if pos.sl is None or new_sl < pos.sl:
                        pos.sl = new_sl
            # SL/TP check
            if pos.side == "BUY":
                if pos.sl and last_price <= pos.sl:
                    pnl = self.broker.close_position(symbol, pos.sl)
                    if pnl is not None:
                        reward = float(np.sign(pnl))
                        self._record_trade(Trade(ts=int(time.time()*1000), symbol=symbol, side="BUY", size=pos.size, entry=pos.entry_price, exit=pos.sl, pnl=pnl))
                        pos = None
                elif pos.tp and last_price >= pos.tp:
                    pnl = self.broker.close_position(symbol, pos.tp)
                    if pnl is not None:
                        reward = float(np.sign(pnl))
                        self._record_trade(Trade(ts=int(time.time()*1000), symbol=symbol, side="BUY", size=pos.size, entry=pos.entry_price, exit=pos.tp, pnl=pnl))
                        pos = None
            else:  # SELL
                if pos.sl and last_price >= pos.sl:
                    pnl = self.broker.close_position(symbol, pos.sl)
                    if pnl is not None:
                        reward = float(np.sign(pnl))
                        self._record_trade(Trade(ts=int(time.time()*1000), symbol=symbol, side="SELL", size=pos.size, entry=pos.entry_price, exit=pos.sl, pnl=pnl))
                        pos = None
                elif pos.tp and last_price <= pos.tp:
                    pnl = self.broker.close_position(symbol, pos.tp)
                    if pnl is not None:
                        reward = float(np.sign(pnl))
                        self._record_trade(Trade(ts=int(time.time()*1000), symbol=symbol, side="SELL", size=pos.size, entry=pos.entry_price, exit=pos.tp, pnl=pnl))
                        pos = None

        # RL training step
        next_state = self.build_state(symbol)
        done = False  # continuing task
        self.agent.remember(state, int(action), float(reward), next_state, done)
        self.agent.replay()

    def run_once_all_symbols(self, symbols: List[str]) -> None:
        for sym in symbols:
            try:
                self.tick_symbol(sym)
            except Exception:
                continue
