from __future__ import annotations

from dataclasses import dataclass
from typing import Deque, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque


class QNetwork(nn.Module):
    def __init__(self, obs_size: int, action_size: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_size, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, action_size),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@dataclass
class DQNConfig:
    gamma: float = 0.99
    lr: float = 1e-3
    batch_size: int = 64
    buffer_size: int = 50_000
    min_buffer: int = 1_000
    tau: float = 0.005
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_decay: int = 10_000


class DQNAgent:
    def __init__(self, obs_size: int, action_size: int, config: DQNConfig):
        self.config = config
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.q = QNetwork(obs_size, action_size).to(self.device)
        self.q_target = QNetwork(obs_size, action_size).to(self.device)
        self.q_target.load_state_dict(self.q.state_dict())
        self.optim = optim.Adam(self.q.parameters(), lr=config.lr)
        self.replay: Deque[Tuple[np.ndarray, int, float, np.ndarray, bool]] = deque(maxlen=config.buffer_size)
        self.total_steps = 0

    def epsilon(self) -> float:
        decay = min(1.0, self.total_steps / self.config.epsilon_decay)
        return self.config.epsilon_start + decay * (self.config.epsilon_end - self.config.epsilon_start)

    def act(self, obs: np.ndarray) -> int:
        if np.random.rand() < self.epsilon():
            return np.random.randint(0, 3)
        obs_t = torch.tensor(obs, dtype=torch.float32, device=self.device).unsqueeze(0)
        with torch.no_grad():
            q_values = self.q(obs_t)
        return int(torch.argmax(q_values, dim=1).item())

    def push(self, s: np.ndarray, a: int, r: float, s2: np.ndarray, done: bool) -> None:
        self.replay.append((s, a, r, s2, done))
        self.total_steps += 1

    def train_step(self) -> None:
        if len(self.replay) < self.config.min_buffer:
            return
        batch = np.random.choice(len(self.replay), size=min(self.config.batch_size, len(self.replay)), replace=False)
        states, actions, rewards, next_states, dones = zip(*(self.replay[i] for i in batch))
        s = torch.tensor(np.array(states), dtype=torch.float32, device=self.device)
        a = torch.tensor(actions, dtype=torch.int64, device=self.device).unsqueeze(1)
        r = torch.tensor(rewards, dtype=torch.float32, device=self.device).unsqueeze(1)
        s2 = torch.tensor(np.array(next_states), dtype=torch.float32, device=self.device)
        d = torch.tensor(dones, dtype=torch.float32, device=self.device).unsqueeze(1)

        q_values = self.q(s).gather(1, a)
        with torch.no_grad():
            next_q = self.q_target(s2).max(1, keepdim=True)[0]
            target = r + self.config.gamma * next_q * (1.0 - d)
        loss = nn.functional.mse_loss(q_values, target)
        self.optim.zero_grad()
        loss.backward()
        self.optim.step()

        # Soft update
        for target_param, param in zip(self.q_target.parameters(), self.q.parameters()):
            target_param.data.copy_(self.config.tau * param.data + (1.0 - self.config.tau) * target_param.data)
