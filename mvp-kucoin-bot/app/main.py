import atexit
import threading
import time
from typing import List

from .config import load_config
from .data import DataManager
from .broker import get_broker
from .rl import DQNAgent, RLConfig
from .engine import Engine
from .ui import create_app

RUNNING = False


def get_running_flag() -> bool:
    return RUNNING


def set_running_flag(val: bool):
    global RUNNING
    RUNNING = val


def trading_loop(engine: Engine, data: DataManager, symbols: List[str]):
    while True:
        if not RUNNING:
            time.sleep(0.5)
            continue
        for sym in symbols:
            try:
                data.update_symbol(sym)
                engine.on_tick(sym)
                time.sleep(0.3)  # basic rate limit
            except Exception as e:
                print(f"tick error {sym}: {e}")
                time.sleep(0.5)


def main():
    cfg = load_config()
    print("Loaded config. Live trading:", cfg.live_trading)

    data = DataManager(cfg)
    syms = data.get_top_symbols(cfg.top_n)
    print("Symbols:", syms)
    data.prime_buffers(syms)

    broker = get_broker(cfg)
    agent = DQNAgent(state_dim=5, action_dim=3, rl_config=RLConfig())
    try:
        agent.load()
    except Exception:
        pass
    engine = Engine(cfg, data, broker, agent)

    t = threading.Thread(target=trading_loop, args=(engine, data, syms), daemon=True)
    t.start()

    def on_exit():
        print("Shutting down...")
        try:
            # Persist RL model
            agent.save()
        except Exception:
            pass
        try:
            # Persist trades to CSV
            import os
            import pandas as pd
            os.makedirs("storage", exist_ok=True)
            if len(engine.trade_log) > 0:
                pd.DataFrame(engine.trade_log).to_csv("storage/trades.csv", index=False)
                print("Wrote trade log to storage/trades.csv")
        except Exception as e:
            print("Failed to write trades.csv:", e)
    atexit.register(on_exit)

    app = create_app(data, engine, get_running_flag, set_running_flag)
    app.run_server(host="0.0.0.0", port=cfg.dashboard_port, debug=False)


if __name__ == "__main__":
    main()
