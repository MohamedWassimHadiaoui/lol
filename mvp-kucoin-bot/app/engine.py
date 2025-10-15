import time
from typing import Dict, List, Optional

import numpy as np

from .config import Config
from .data import DataManager
from .strategies import ScalpingMA, Breakout20, RSIReversal
from .risk import position_size, sl_tp, trailing_stop_update
from .broker import Position, PaperBroker
from .rl import DQNAgent, RLConfig


class Engine:
    def __init__(self, config: Config, data: DataManager, broker, agent: DQNAgent):
        self.config = config
        self.data = data
        self.broker = broker
        self.agent = agent

        self.scalp = ScalpingMA()
        self.breakout = Breakout20()
        self.rsi = RSIReversal()

        self.open_positions: Dict[str, Position] = {}
        self.trade_log: List[dict] = []

    def _get_side_flag(self, side: Optional[str]) -> int:
        if side == "BUY":
            return 1
        if side == "SELL":
            return -1
        return 0

    def _build_state(self, symbol: str, last_close: float, prev_close: float, signals: Dict[str, Optional[str]], pos: Optional[Position]) -> np.ndarray:
        last_ret = (last_close / prev_close - 1.0) if prev_close > 0 else 0.0
        scalp_flag = 1.0 if signals.get("scalp") else 0.0
        breakout_flag = 1.0 if signals.get("breakout") else 0.0
        rsi_flag = 1.0 if signals.get("rsi") else 0.0
        pos_flag = float(self._get_side_flag(pos.side if pos else None))
        return np.array([last_ret, scalp_flag, breakout_flag, rsi_flag, pos_flag], dtype=np.float32)

    def _decide_action(self, state: np.ndarray) -> int:
        # 0=HOLD, 1=BUY, 2=SELL
        return self.agent.act(state)

    def _maybe_close(self, symbol: str, price: float) -> Optional[float]:
        pos = self.open_positions.get(symbol)
        if not pos:
            return None
        # Check SL/TP
        if pos.side == "BUY":
            # Trailing check
            if self.config.trailing_stop and pos.trailing is not None and price <= pos.trailing:
                prev = pos
                pnl = self.broker.close_position(symbol, price)
                self.open_positions.pop(symbol, None)
                if pnl is not None:
                    self.trade_log.append({
                        "time": int(time.time()),
                        "symbol": symbol,
                        "side": prev.side,
                        "size": prev.size,
                        "entry": prev.entry,
                        "exit": price,
                        "pnl": pnl,
                    })
                return pnl
            if price <= pos.stop_loss or price >= pos.take_profit:
                prev = pos
                pnl = self.broker.close_position(symbol, price)
                self.open_positions.pop(symbol, None)
                if pnl is not None:
                    self.trade_log.append({
                        "time": int(time.time()),
                        "symbol": symbol,
                        "side": prev.side,
                        "size": prev.size,
                        "entry": prev.entry,
                        "exit": price,
                        "pnl": pnl,
                    })
                return pnl
        else:
            if self.config.trailing_stop and pos.trailing is not None and price >= pos.trailing:
                prev = pos
                pnl = self.broker.close_position(symbol, price)
                self.open_positions.pop(symbol, None)
                if pnl is not None:
                    self.trade_log.append({
                        "time": int(time.time()),
                        "symbol": symbol,
                        "side": prev.side,
                        "size": prev.size,
                        "entry": prev.entry,
                        "exit": price,
                        "pnl": pnl,
                    })
                return pnl
            if price >= pos.stop_loss or price <= pos.take_profit:
                prev = pos
                pnl = self.broker.close_position(symbol, price)
                self.open_positions.pop(symbol, None)
                if pnl is not None:
                    self.trade_log.append({
                        "time": int(time.time()),
                        "symbol": symbol,
                        "side": prev.side,
                        "size": prev.size,
                        "entry": prev.entry,
                        "exit": price,
                        "pnl": pnl,
                    })
                return pnl
        return None

    def _open_position(self, symbol: str, side: str, price: float):
        equity = self.broker.get_equity()
        # Simple stop at config distance
        s = sl_tp(self.config, price, side)
        # If stop equals entry due to zero pct, guard
        if s.stop_loss == price:
            return
        size = position_size(self.config, equity, price, s.stop_loss)
        if size <= 0:
            return
        if isinstance(self.broker, PaperBroker):
            pos = self.broker.place_market(symbol, side, size, price, s.stop_loss, s.take_profit)
        else:
            self.broker.place_market(symbol, side, size)
            pos = Position(symbol=symbol, side=side, size=size, entry=price, stop_loss=s.stop_loss, take_profit=s.take_profit)
        # Initialize trailing stop if enabled
        if self.config.trailing_stop:
            if side == "BUY":
                pos.trailing = price * (1 - float(self.config.trailing_callback))
            else:
                pos.trailing = price * (1 + float(self.config.trailing_callback))
        self.open_positions[symbol] = pos

    def on_tick(self, symbol: str):
        df = self.data.get_bars_df(symbol)
        if df is None or len(df) < 3:
            return
        last_close = float(df["close"].iloc[-1])
        prev_close = float(df["close"].iloc[-2])

        # Strategy signals
        sig_scalp = self.scalp.generate_signal(df)
        sig_break = self.breakout.generate_signal(df)
        sig_rsi = self.rsi.generate_signal(df)
        signals = {"scalp": sig_scalp, "breakout": sig_break, "rsi": sig_rsi}

        # Build state and get RL action
        pos = self.open_positions.get(symbol)
        state = self._build_state(symbol, last_close, prev_close, signals, pos)
        action = self._decide_action(state)

        # Determine intent
        if action == 1 and (pos is None):
            self._open_position(symbol, "BUY", last_close)
        elif action == 2 and (pos is None):
            self._open_position(symbol, "SELL", last_close)
        elif action == 1 and pos and pos.side == "SELL":
            prev = pos
            pnl = self.broker.close_position(symbol, last_close)
            if pnl is not None:
                self.open_positions.pop(symbol, None)
                self.trade_log.append({
                    "time": int(df["ts"].iloc[-1]),
                    "symbol": symbol,
                    "side": prev.side,
                    "size": prev.size,
                    "entry": prev.entry,
                    "exit": last_close,
                    "pnl": pnl,
                })
                reward = float(np.sign(pnl))
                next_state = self._build_state(symbol, last_close, prev_close, signals, None)
                self.agent.remember(state, 1, reward, next_state, True)
                self.agent.replay()
        elif action == 2 and pos and pos.side == "BUY":
            prev = pos
            pnl = self.broker.close_position(symbol, last_close)
            if pnl is not None:
                self.open_positions.pop(symbol, None)
                self.trade_log.append({
                    "time": int(df["ts"].iloc[-1]),
                    "symbol": symbol,
                    "side": prev.side,
                    "size": prev.size,
                    "entry": prev.entry,
                    "exit": last_close,
                    "pnl": pnl,
                })
                reward = float(np.sign(pnl))
                next_state = self._build_state(symbol, last_close, prev_close, signals, None)
                self.agent.remember(state, 2, reward, next_state, True)
                self.agent.replay()

        # Update trailing if enabled
        pos_after = self.open_positions.get(symbol)
        if self.config.trailing_stop and pos_after is not None:
            updated = trailing_stop_update(
                current_price=last_close,
                side=pos_after.side,
                current_trailing=pos_after.trailing,
                callback_pct=float(self.config.trailing_callback),
            )
            pos_after.trailing = updated

        # Manage open position SL/TP/Trailing
        pnl = self._maybe_close(symbol, last_close)
        if pnl is not None:
            reward = float(np.sign(pnl))
            next_state = self._build_state(symbol, last_close, prev_close, signals, None)
            self.agent.remember(state, 0, reward, next_state, True)
            self.agent.replay()

    def get_open_position_view(self, symbol: str, last_price: float) -> Optional[dict]:
        pos = self.open_positions.get(symbol)
        if not pos:
            return None
        if pos.side == "BUY":
            upl = (last_price - pos.entry) * pos.size
        else:
            upl = (pos.entry - last_price) * pos.size
        return {
            "symbol": pos.symbol,
            "side": pos.side,
            "size": pos.size,
            "entry": pos.entry,
            "stop_loss": pos.stop_loss,
            "take_profit": pos.take_profit,
            "upl": upl,
        }
