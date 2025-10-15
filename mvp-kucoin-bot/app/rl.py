from __future__ import annotations
import os
import random
import math
from dataclasses import dataclass, field
from typing import Deque, List, Tuple
from collections import deque

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim


DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class DQN(nn.Module):
    def __init__(self, input_dim: int, hidden: int = 32, num_actions: int = 3):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, num_actions),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@dataclass
class ReplayBuffer:
    capacity: int = 5000
    buffer: Deque[Tuple[np.ndarray, int, float, np.ndarray, bool]] = field(default_factory=lambda: deque(maxlen=5000))

    def push(self, state: np.ndarray, action: int, reward: float, next_state: np.ndarray, done: bool) -> None:
        self.buffer.append((state, action, reward, next_state, done))

    def sample(self, batch_size: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        batch = random.sample(self.buffer, batch_size)
        state, action, reward, next_state, done = map(np.array, zip(*batch))
        return state, action, reward, next_state, done

    def __len__(self) -> int:
        return len(self.buffer)


@dataclass
class DQNAgent:
    state_dim: int
    action_dim: int = 3
    gamma: float = 0.99
    epsilon: float = 1.0
    epsilon_min: float = 0.1
    epsilon_decay: float = 0.999
    lr: float = 1e-3
    batch_size: int = 32
    target_update_interval: int = 200

    policy_net: DQN = field(init=False)
    target_net: DQN = field(init=False)
    optimizer: optim.Optimizer = field(init=False)
    memory: ReplayBuffer = field(default_factory=ReplayBuffer)
    steps_done: int = 0

    def __post_init__(self):
        self.policy_net = DQN(self.state_dim).to(DEVICE)
        self.target_net = DQN(self.state_dim).to(DEVICE)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.lr)

    def act(self, state: np.ndarray) -> int:
        self.steps_done += 1
        if random.random() < self.epsilon:
            action = random.randrange(self.action_dim)
        else:
            with torch.no_grad():
                s = torch.tensor(state, dtype=torch.float32, device=DEVICE).unsqueeze(0)
                q_values = self.policy_net(s)
                action = int(torch.argmax(q_values, dim=1).item())
        # Epsilon decay
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return action

    def remember(self, state: np.ndarray, action: int, reward: float, next_state: np.ndarray, done: bool) -> None:
        self.memory.push(state, action, reward, next_state, done)

    def replay(self) -> None:
        if len(self.memory) < self.batch_size:
            return
        states, actions, rewards, next_states, dones = self.memory.sample(self.batch_size)
        states_t = torch.tensor(states, dtype=torch.float32, device=DEVICE)
        actions_t = torch.tensor(actions, dtype=torch.int64, device=DEVICE).unsqueeze(-1)
        rewards_t = torch.tensor(rewards, dtype=torch.float32, device=DEVICE).unsqueeze(-1)
        next_states_t = torch.tensor(next_states, dtype=torch.float32, device=DEVICE)
        dones_t = torch.tensor(dones.astype(np.float32), dtype=torch.float32, device=DEVICE).unsqueeze(-1)

        q_values = self.policy_net(states_t).gather(1, actions_t)
        with torch.no_grad():
            next_q = self.target_net(next_states_t).max(1, keepdim=True)[0]
            target = rewards_t + self.gamma * next_q * (1 - dones_t)
        loss = nn.functional.mse_loss(q_values, target)

        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        if self.steps_done % self.target_update_interval == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

    def save(self, path: str = "./models/dqn.pth") -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            "policy_state": self.policy_net.state_dict(),
            "target_state": self.target_net.state_dict(),
            "epsilon": self.epsilon,
        }, path)

    def load(self, path: str = "./models/dqn.pth") -> None:
        if not os.path.exists(path):
            return
        ckpt = torch.load(path, map_location=DEVICE)
        self.policy_net.load_state_dict(ckpt.get("policy_state", {}))
        self.target_net.load_state_dict(ckpt.get("target_state", {}))
        self.epsilon = float(ckpt.get("epsilon", 1.0))
