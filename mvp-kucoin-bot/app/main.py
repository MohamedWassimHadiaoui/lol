from __future__ import annotations
import threading
import time
import logging
from typing import List

from .config import load_config
from .data import DataClient, get_top_symbols
from .risk import RiskManager
from .broker import get_broker
from .rl import DQNAgent
from .engine import Engine
from .ui import create_app, RUNNING_FLAG

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger(__name__)


def trading_loop(engine: Engine, symbols: List[str]):
    while True:
        if RUNNING_FLAG.get("running"):
            engine.run_once_all_symbols(symbols)
        time.sleep(0.5)


def main():
    cfg = load_config()
    logger.info("Loaded config: live=%s top_n=%s timeframe=%s", cfg.live_trading, cfg.top_n, cfg.timeframe)

    data = DataClient(cfg)
    symbols = get_top_symbols(cfg, cfg.top_n)
    logger.info("Symbols: %s", symbols)
    # prime buffers
    for s in symbols:
        try:
            data.update_symbol(s)
            time.sleep(0.2)
        except Exception:
            continue

    risk = RiskManager(cfg)
    broker = get_broker(cfg)

    # RL agent: state is [ret, s1, s2, s3, pos]
    agent = DQNAgent(state_dim=5)
    agent.load("./models/dqn.pth")

    engine = Engine(cfg=cfg, data=data, risk=risk, broker=broker, agent=agent)

    # start trading loop thread
    t = threading.Thread(target=trading_loop, args=(engine, symbols), daemon=True)
    t.start()

    app = create_app(cfg, data, engine, symbols)

    try:
        # Dash 3 uses app.run
        app.run(host="0.0.0.0", port=cfg.dashboard_port, debug=False)
    except KeyboardInterrupt:
        pass
    finally:
        RUNNING_FLAG["running"] = False
        try:
            agent.save("./models/dqn.pth")
        except Exception:
            logger.exception("Failed to save agent")


if __name__ == "__main__":
    main()
