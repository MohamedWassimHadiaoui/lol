import os
import random
from collections import deque
from dataclasses import dataclass
from typing import Deque, List, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim


DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class DQN(nn.Module):
    def __init__(self, input_dim: int, output_dim: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 32),
            nn.ReLU(),
            nn.Linear(32, output_dim),
        )

    def forward(self, x):
        return self.net(x)


@dataclass
class RLConfig:
    gamma: float = 0.99
    epsilon_start: float = 1.0
    epsilon_min: float = 0.1
    epsilon_decay: float = 0.995
    lr: float = 1e-3
    buffer_size: int = 5000
    batch_size: int = 32
    target_update: int = 200
    model_path: str = "./models/dqn.pth"


class DQNAgent:
    def __init__(self, state_dim: int, action_dim: int, rl_config: RLConfig = RLConfig()):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.cfg = rl_config

        self.policy_net = DQN(state_dim, action_dim).to(DEVICE)
        self.target_net = DQN(state_dim, action_dim).to(DEVICE)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.cfg.lr)
        self.criterion = nn.MSELoss()

        self.memory: Deque[Tuple[np.ndarray, int, float, np.ndarray, bool]] = deque(maxlen=self.cfg.buffer_size)
        self.epsilon = self.cfg.epsilon_start
        self.steps = 0

    def act(self, state: np.ndarray) -> int:
        if random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        with torch.no_grad():
            state_t = torch.tensor(state, dtype=torch.float32, device=DEVICE).unsqueeze(0)
            q_values = self.policy_net(state_t)
            return int(torch.argmax(q_values, dim=1).item())

    def remember(self, state, action, reward, next_state, done):
        self.memory.append((state, action, reward, next_state, done))

    def replay(self):
        if len(self.memory) < self.cfg.batch_size:
            return
        batch = random.sample(self.memory, self.cfg.batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)

        states_t = torch.tensor(np.array(states), dtype=torch.float32, device=DEVICE)
        actions_t = torch.tensor(actions, dtype=torch.int64, device=DEVICE).unsqueeze(1)
        rewards_t = torch.tensor(rewards, dtype=torch.float32, device=DEVICE).unsqueeze(1)
        next_states_t = torch.tensor(np.array(next_states), dtype=torch.float32, device=DEVICE)
        dones_t = torch.tensor(dones, dtype=torch.float32, device=DEVICE).unsqueeze(1)

        q_values = self.policy_net(states_t).gather(1, actions_t)
        with torch.no_grad():
            next_q = self.target_net(next_states_t).max(1, keepdim=True)[0]
            target = rewards_t + (1 - dones_t) * self.cfg.gamma * next_q

        loss = self.criterion(q_values, target)
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        self.steps += 1
        self.epsilon = max(self.cfg.epsilon_min, self.epsilon * self.cfg.epsilon_decay)
        if self.steps % self.cfg.target_update == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

    def save(self):
        os.makedirs(os.path.dirname(self.cfg.model_path), exist_ok=True)
        torch.save(self.policy_net.state_dict(), self.cfg.model_path)

    def load(self):
        if os.path.exists(self.cfg.model_path):
            self.policy_net.load_state_dict(torch.load(self.cfg.model_path, map_location=DEVICE))
            self.target_net.load_state_dict(self.policy_net.state_dict())
