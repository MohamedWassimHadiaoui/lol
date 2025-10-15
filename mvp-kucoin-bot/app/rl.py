"""
Reinforcement Learning module with tiny DQN agent
"""
import os
import random
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
from typing import List, Tuple, Dict, Optional

class DQN(nn.Module):
    """Small Deep Q-Network"""
    
    def __init__(self, state_size: int = 5, hidden_size: int = 32, action_size: int = 3):
        super(DQN, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(state_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, action_size)
        )
    
    def forward(self, x):
        return self.network(x)

class ReplayBuffer:
    """Experience replay buffer"""
    
    def __init__(self, capacity: int = 5000):
        self.buffer = deque(maxlen=capacity)
    
    def push(self, state, action, reward, next_state, done):
        """Add experience to buffer"""
        self.buffer.append((state, action, reward, next_state, done))
    
    def sample(self, batch_size: int) -> List[Tuple]:
        """Sample batch from buffer"""
        return random.sample(self.buffer, batch_size)
    
    def __len__(self):
        return len(self.buffer)

class DQNAgent:
    """DQN Agent with epsilon-greedy exploration"""
    
    def __init__(self, state_size: int = 5, action_size: int = 3, lr: float = 0.001):
        self.state_size = state_size
        self.action_size = action_size
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Networks
        self.q_network = DQN(state_size, 32, action_size).to(self.device)
        self.target_network = DQN(state_size, 32, action_size).to(self.device)
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=lr)
        
        # Hyperparameters
        self.epsilon = 1.0
        self.epsilon_min = 0.1
        self.epsilon_decay = 0.995
        self.gamma = 0.95
        self.batch_size = 32
        self.target_update_freq = 200
        self.step_count = 0
        
        # Replay buffer
        self.memory = ReplayBuffer(5000)
        
        # Action mapping: 0=HOLD, 1=BUY, 2=SELL
        self.actions = ['HOLD', 'BUY', 'SELL']
        
        print(f"DQN Agent initialized on {self.device}")
        print(f"State size: {state_size}, Action size: {action_size}")
    
    def get_state(self, bars: List[List], signals: Dict[str, Optional[str]], position: Optional[Dict]) -> np.ndarray:
        """
        Create state vector from market data and signals
        
        State vector (5 dimensions):
        - Last return (close[-1]/close[-2] - 1)
        - Scalping signal flag (1 if BUY, -1 if SELL, 0 if None)
        - Breakout signal flag (1 if BUY, -1 if SELL, 0 if None)
        - RSI signal flag (1 if BUY, -1 if SELL, 0 if None)
        - Position flag (-1 if SELL position, 0 if flat, 1 if BUY position)
        """
        state = np.zeros(5)
        
        # Last return
        if len(bars) >= 2:
            close_curr = bars[-1][4]  # current close
            close_prev = bars[-2][4]  # previous close
            if close_prev > 0:
                state[0] = (close_curr / close_prev) - 1
        
        # Strategy signals
        signal_map = {'BUY': 1, 'SELL': -1, None: 0}
        
        state[1] = signal_map.get(signals.get('scalping'), 0)
        state[2] = signal_map.get(signals.get('breakout'), 0)
        state[3] = signal_map.get(signals.get('rsi_reversal'), 0)
        
        # Position flag
        if position:
            state[4] = 1 if position.get('side') == 'BUY' else -1
        else:
            state[4] = 0
        
        return state
    
    def act(self, state: np.ndarray) -> int:
        """Choose action using epsilon-greedy policy"""
        if random.random() < self.epsilon:
            return random.randint(0, self.action_size - 1)
        
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        q_values = self.q_network(state_tensor)
        return q_values.argmax().item()
    
    def remember(self, state: np.ndarray, action: int, reward: float, next_state: np.ndarray, done: bool):
        """Store experience in replay buffer"""
        self.memory.push(state, action, reward, next_state, done)
    
    def replay(self):
        """Train the network on a batch of experiences"""
        if len(self.memory) < self.batch_size:
            return
        
        batch = self.memory.sample(self.batch_size)
        states = torch.FloatTensor([e[0] for e in batch]).to(self.device)
        actions = torch.LongTensor([e[1] for e in batch]).to(self.device)
        rewards = torch.FloatTensor([e[2] for e in batch]).to(self.device)
        next_states = torch.FloatTensor([e[3] for e in batch]).to(self.device)
        dones = torch.BoolTensor([e[4] for e in batch]).to(self.device)
        
        current_q_values = self.q_network(states).gather(1, actions.unsqueeze(1))
        next_q_values = self.target_network(next_states).max(1)[0].detach()
        target_q_values = rewards + (self.gamma * next_q_values * ~dones)
        
        loss = nn.MSELoss()(current_q_values.squeeze(), target_q_values)
        
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Update epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        # Update target network
        self.step_count += 1
        if self.step_count % self.target_update_freq == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())
    
    def calculate_reward(self, position_before: Optional[Dict], position_after: Optional[Dict], 
                        trade_pnl: float = 0.0) -> float:
        """
        Calculate reward for the agent
        
        Args:
            position_before: Position before action
            position_after: Position after action
            trade_pnl: Realized PnL if position was closed
            
        Returns:
            Reward value
        """
        reward = 0.0
        
        # Reward for realized PnL
        if trade_pnl != 0:
            # Scale PnL to reasonable reward range
            reward += np.tanh(trade_pnl / 100.0)  # Normalize around $100 PnL
        
        # Small penalty for holding (encourage action)
        if position_before == position_after:
            reward -= 0.01
        
        # Small reward for taking action
        else:
            reward += 0.01
        
        return reward
    
    def save(self, filepath: str = "./models/dqn.pth"):
        """Save model weights"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        torch.save({
            'q_network_state_dict': self.q_network.state_dict(),
            'target_network_state_dict': self.target_network.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
            'step_count': self.step_count
        }, filepath)
        print(f"Model saved to {filepath}")
    
    def load(self, filepath: str = "./models/dqn.pth"):
        """Load model weights"""
        if os.path.exists(filepath):
            try:
                checkpoint = torch.load(filepath, map_location=self.device)
                self.q_network.load_state_dict(checkpoint['q_network_state_dict'])
                self.target_network.load_state_dict(checkpoint['target_network_state_dict'])
                self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
                self.epsilon = checkpoint.get('epsilon', self.epsilon)
                self.step_count = checkpoint.get('step_count', 0)
                print(f"Model loaded from {filepath}")
                print(f"Epsilon: {self.epsilon:.3f}, Steps: {self.step_count}")
                return True
            except Exception as e:
                print(f"Error loading model: {e}")
                return False
        else:
            print(f"Model file not found: {filepath}")
            return False
    
    def get_action_name(self, action: int) -> str:
        """Get action name from action index"""
        return self.actions[action] if 0 <= action < len(self.actions) else "UNKNOWN"
    
    def get_stats(self) -> Dict:
        """Get agent statistics"""
        return {
            'epsilon': self.epsilon,
            'step_count': self.step_count,
            'memory_size': len(self.memory),
            'device': str(self.device)
        }

# Global agent instance (will be initialized in main)
agent = None