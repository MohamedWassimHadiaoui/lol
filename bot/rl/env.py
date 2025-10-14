from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import gymnasium as gym
import numpy as np
import pandas as pd

from ..strategies.selector import default_selector


@dataclass
class TradingEnvConfig:
    initial_balance: float = 1000.0
    leverage: int = 5


class TradingEnv(gym.Env):
    metadata = {"render.modes": ["human"]}

    def __init__(self, df: pd.DataFrame, config: TradingEnvConfig):
        super().__init__()
        self.df = df.reset_index(drop=True)
        self.config = config
        self.selector = default_selector()
        self.action_space = gym.spaces.Discrete(3)  # 0 hold, 1 buy, 2 sell
        self.observation_space = gym.spaces.Box(low=-np.inf, high=np.inf, shape=(10,), dtype=np.float32)
        self.reset()

    def _get_obs(self) -> np.ndarray:
        row = self.df.iloc[self.t]
        obs = np.array(
            [
                row["close"],
                row["bb_high"],
                row["bb_low"],
                row["bb_mid"],
                row["macd"],
                row["macd_signal"],
                row["macd_hist"],
                row["rsi"],
                float(self.position_size),
                float(self.entry_price),
            ],
            dtype=np.float32,
        )
        return obs

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.balance = self.config.initial_balance
        self.position_size = 0.0
        self.entry_price = 0.0
        self.t = 50  # warmup
        return self._get_obs(), {}

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, dict]:
        price = self.df.iloc[self.t]["close"]
        reward = 0.0

        if action == 1:  # buy
            self.entry_price = price
            self.position_size = 1.0
        elif action == 2:  # sell/close
            reward = (price - self.entry_price) * self.position_size
            self.balance += reward
            self.position_size = 0.0
            self.entry_price = 0.0
        # else hold: reward will be unrealized PnL change

        self.t += 1
        terminated = self.t >= len(self.df) - 1
        truncated = self.balance <= 0
        obs = self._get_obs()
        return obs, reward, terminated, truncated, {"balance": self.balance}
