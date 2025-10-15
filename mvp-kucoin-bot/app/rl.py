"""
Reinforcement Learning: DQN agent
"""
import os
import random
import numpy as np
from collections import deque
from typing import List, Tuple, Optional

import torch
import torch.nn as nn
import torch.optim as optim


class DQNNetwork(nn.Module):
    """Small MLP for DQN"""
    
    def __init__(self, state_size: int, action_size: int, hidden_size: int = 32):
        super(DQNNetwork, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_size)
        )
    
    def forward(self, x):
        return self.network(x)


class DQNAgent:
    """
    DQN Agent with epsilon-greedy exploration, replay buffer, and target network.
    
    Actions:
        0: HOLD
        1: BUY
        2: SELL
    """
    
    def __init__(
        self,
        state_size: int = 6,
        action_size: int = 3,
        hidden_size: int = 32,
        learning_rate: float = 0.001,
        gamma: float = 0.95,
        epsilon_start: float = 1.0,
        epsilon_min: float = 0.1,
        epsilon_decay: float = 0.995,
        batch_size: int = 32,
        buffer_size: int = 5000,
        target_update_freq: int = 200
    ):
        self.state_size = state_size
        self.action_size = action_size
        self.gamma = gamma
        self.epsilon = epsilon_start
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.batch_size = batch_size
        self.target_update_freq = target_update_freq
        
        # Networks
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.policy_net = DQNNetwork(state_size, action_size, hidden_size).to(self.device)
        self.target_net = DQNNetwork(state_size, action_size, hidden_size).to(self.device)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()
        
        # Optimizer
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=learning_rate)
        self.criterion = nn.MSELoss()
        
        # Replay buffer: (state, action, reward, next_state, done)
        self.memory = deque(maxlen=buffer_size)
        
        # Step counter for target network updates
        self.steps = 0
        
        print(f"🤖 DQN Agent initialized | State: {state_size} | Actions: {action_size} | Device: {self.device}")
    
    def act(self, state: np.ndarray, greedy: bool = False) -> int:
        """
        Select action using epsilon-greedy policy.
        
        Args:
            state: Current state vector
            greedy: If True, always choose best action (no exploration)
        
        Returns:
            Action index (0=HOLD, 1=BUY, 2=SELL)
        """
        if not greedy and random.random() < self.epsilon:
            return random.randrange(self.action_size)
        
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            q_values = self.policy_net(state_tensor)
            return q_values.argmax().item()
    
    def remember(self, state: np.ndarray, action: int, reward: float, 
                 next_state: np.ndarray, done: bool):
        """Store experience in replay buffer"""
        self.memory.append((state, action, reward, next_state, done))
    
    def replay(self):
        """
        Train the network using a batch from replay buffer.
        """
        if len(self.memory) < self.batch_size:
            return
        
        # Sample batch
        batch = random.sample(self.memory, self.batch_size)
        
        states = torch.FloatTensor([exp[0] for exp in batch]).to(self.device)
        actions = torch.LongTensor([exp[1] for exp in batch]).to(self.device)
        rewards = torch.FloatTensor([exp[2] for exp in batch]).to(self.device)
        next_states = torch.FloatTensor([exp[3] for exp in batch]).to(self.device)
        dones = torch.FloatTensor([exp[4] for exp in batch]).to(self.device)
        
        # Current Q values
        current_q_values = self.policy_net(states).gather(1, actions.unsqueeze(1))
        
        # Next Q values from target network
        with torch.no_grad():
            next_q_values = self.target_net(next_states).max(1)[0]
            target_q_values = rewards + (1 - dones) * self.gamma * next_q_values
        
        # Compute loss
        loss = self.criterion(current_q_values.squeeze(), target_q_values)
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Update target network
        self.steps += 1
        if self.steps % self.target_update_freq == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())
        
        # Decay epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
    
    def save(self, path: str = "./models/dqn.pth"):
        """Save model weights"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'policy_net': self.policy_net.state_dict(),
            'target_net': self.target_net.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
            'steps': self.steps
        }, path)
        print(f"💾 Model saved to {path}")
    
    def load(self, path: str = "./models/dqn.pth"):
        """Load model weights"""
        if not os.path.exists(path):
            print(f"⚠️  Model file not found: {path}")
            return False
        
        checkpoint = torch.load(path, map_location=self.device)
        self.policy_net.load_state_dict(checkpoint['policy_net'])
        self.target_net.load_state_dict(checkpoint['target_net'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.epsilon = checkpoint.get('epsilon', self.epsilon)
        self.steps = checkpoint.get('steps', 0)
        
        print(f"✅ Model loaded from {path} | Epsilon: {self.epsilon:.3f} | Steps: {self.steps}")
        return True


def build_state(
    bars: List[List],
    strategy_signals: dict,
    current_position: Optional[int] = None
) -> np.ndarray:
    """
    Build state vector from market data, strategy signals, and position.
    
    State vector (6 dimensions):
        - Last return (close[-1] / close[-2] - 1)
        - ScalpingMA signal (1 if BUY, -1 if SELL, 0 if None)
        - Breakout20 signal (1 if BUY, -1 if SELL, 0 if None)
        - RSIReversal signal (1 if BUY, -1 if SELL, 0 if None)
        - Position flag (-1 if SHORT, 0 if flat, 1 if LONG)
        - Unrealized PnL % (normalized, 0 if no position)
    
    Args:
        bars: List of OHLCV bars
        strategy_signals: Dict of strategy signals {"strategy_name": "BUY"/"SELL"/None}
        current_position: Current position side ("BUY", "SELL", or None)
    
    Returns:
        State vector as numpy array
    """
    # Last return
    if len(bars) >= 2:
        last_return = (bars[-1][4] / bars[-2][4]) - 1.0
    else:
        last_return = 0.0
    
    # Strategy signals as numeric
    def signal_to_num(signal):
        if signal == "BUY":
            return 1.0
        elif signal == "SELL":
            return -1.0
        else:
            return 0.0
    
    scalping_signal = signal_to_num(strategy_signals.get("ScalpingMA"))
    breakout_signal = signal_to_num(strategy_signals.get("Breakout20"))
    rsi_signal = signal_to_num(strategy_signals.get("RSIReversal"))
    
    # Position flag
    if current_position == "BUY":
        position_flag = 1.0
    elif current_position == "SELL":
        position_flag = -1.0
    else:
        position_flag = 0.0
    
    # Unrealized PnL % (placeholder, can be enhanced)
    upnl_pct = 0.0
    
    state = np.array([
        last_return,
        scalping_signal,
        breakout_signal,
        rsi_signal,
        position_flag,
        upnl_pct
    ], dtype=np.float32)
    
    return state


def action_to_string(action: int) -> str:
    """Convert action index to string"""
    actions = {0: "HOLD", 1: "BUY", 2: "SELL"}
    return actions.get(action, "HOLD")
