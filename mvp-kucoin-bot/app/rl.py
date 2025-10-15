"""Reinforcement Learning DQN agent for trading decisions."""

import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random
from collections import deque
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class DQN(nn.Module):
    """Deep Q-Network for trading decisions."""
    
    def __init__(self, input_size: int, hidden_size: int = 32, output_size: int = 3):
        super(DQN, self).__init__()
        self.fc1 = nn.Linear(input_size, hidden_size)
        self.fc2 = nn.Linear(hidden_size, hidden_size)
        self.fc3 = nn.Linear(hidden_size, output_size)
        self.relu = nn.ReLU()
    
    def forward(self, x):
        x = self.relu(self.fc1(x))
        x = self.relu(self.fc2(x))
        x = self.fc3(x)
        return x

class ReplayBuffer:
    """Experience replay buffer for DQN training."""
    
    def __init__(self, capacity: int = 5000):
        self.buffer = deque(maxlen=capacity)
        self.capacity = capacity
    
    def push(self, state, action, reward, next_state, done):
        """Add experience to buffer."""
        self.buffer.append((state, action, reward, next_state, done))
    
    def sample(self, batch_size: int) -> List[Tuple]:
        """Sample a batch of experiences."""
        return random.sample(self.buffer, min(batch_size, len(self.buffer)))
    
    def __len__(self):
        return len(self.buffer)

class DQNAgent:
    """DQN agent for trading decisions."""
    
    def __init__(self, config, input_size: int = 5):
        self.config = config
        self.input_size = input_size
        self.action_size = 3  # HOLD=0, BUY=1, SELL=2
        
        # Neural networks
        self.q_network = DQN(input_size, config.DQN_HIDDEN_SIZE, self.action_size)
        self.target_network = DQN(input_size, config.DQN_HIDDEN_SIZE, self.action_size)
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=0.001)
        
        # Training parameters
        self.epsilon = config.DQN_EPSILON_START
        self.epsilon_min = config.DQN_EPSILON_MIN
        self.epsilon_decay = config.DQN_EPSILON_DECAY
        self.batch_size = config.DQN_BATCH_SIZE
        self.target_update = config.DQN_TARGET_UPDATE
        
        # Experience replay
        self.memory = ReplayBuffer(config.DQN_REPLAY_BUFFER_SIZE)
        
        # Training state
        self.step_count = 0
        self.episode_rewards = []
        
        # Initialize target network
        self.update_target_network()
        
        logger.info(f"DQN Agent initialized: input_size={input_size}, hidden_size={config.DQN_HIDDEN_SIZE}")
    
    def get_state_vector(self, symbol: str, data_manager, strategies, broker) -> np.ndarray:
        """Build state vector for a symbol.
        
        State vector components:
        - Last return (close[-1]/close[-2]-1)
        - 3 strategy flags (1 if signal present else 0)
        - Position flag (-1,0,1 for short,flat,long)
        """
        state = np.zeros(self.input_size)
        
        try:
            # Get latest bars
            bars = data_manager.get_latest_bars(symbol, 2)
            if len(bars) < 2:
                return state
            
            # 1. Last return
            current_close = bars[-1][4]
            previous_close = bars[-2][4]
            if previous_close > 0:
                state[0] = (current_close / previous_close) - 1
            
            # 2-4. Strategy signals
            strategy_signals = strategies.get_signals(symbol, bars)
            strategy_names = ['scalping_ma', 'breakout_20', 'rsi_reversal']
            
            for i, strategy_name in enumerate(strategy_names):
                signal = strategy_signals.get(strategy_name)
                if signal == "BUY":
                    state[1 + i] = 1.0
                elif signal == "SELL":
                    state[1 + i] = -1.0
                else:
                    state[1 + i] = 0.0
            
            # 5. Position flag
            position = broker.get_position(symbol)
            if position:
                if position['side'] == "BUY":
                    state[4] = 1.0
                elif position['side'] == "SELL":
                    state[4] = -1.0
                else:
                    state[4] = 0.0
            else:
                state[4] = 0.0
                
        except Exception as e:
            logger.error(f"Error building state vector for {symbol}: {e}")
        
        return state
    
    def act(self, state: np.ndarray) -> int:
        """Choose action using epsilon-greedy policy."""
        if random.random() < self.epsilon:
            # Random action
            action = random.randint(0, self.action_size - 1)
        else:
            # Greedy action
            with torch.no_grad():
                state_tensor = torch.FloatTensor(state).unsqueeze(0)
                q_values = self.q_network(state_tensor)
                action = q_values.argmax().item()
        
        return action
    
    def remember(self, state, action, reward, next_state, done):
        """Store experience in replay buffer."""
        self.memory.push(state, action, reward, next_state, done)
    
    def replay(self):
        """Train the agent on a batch of experiences."""
        if len(self.memory) < self.batch_size:
            return
        
        # Sample batch
        batch = self.memory.sample(self.batch_size)
        states = torch.FloatTensor([e[0] for e in batch])
        actions = torch.LongTensor([e[1] for e in batch])
        rewards = torch.FloatTensor([e[2] for e in batch])
        next_states = torch.FloatTensor([e[3] for e in batch])
        dones = torch.BoolTensor([e[4] for e in batch])
        
        # Current Q values
        current_q_values = self.q_network(states).gather(1, actions.unsqueeze(1))
        
        # Next Q values from target network
        with torch.no_grad():
            next_q_values = self.target_network(next_states).max(1)[0]
            target_q_values = rewards + (0.99 * next_q_values * ~dones)
        
        # Compute loss
        loss = nn.MSELoss()(current_q_values.squeeze(), target_q_values)
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Update epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        self.step_count += 1
        
        # Update target network
        if self.step_count % self.target_update == 0:
            self.update_target_network()
    
    def update_target_network(self):
        """Copy weights from main network to target network."""
        self.target_network.load_state_dict(self.q_network.state_dict())
    
    def calculate_reward(self, symbol: str, broker, current_price: float, 
                        previous_price: float) -> float:
        """Calculate reward for the agent.
        
        Reward is based on PnL from position changes.
        """
        try:
            position = broker.get_position(symbol)
            if not position:
                return 0.0  # No position, no reward
            
            # Calculate unrealized PnL
            entry_price = position['entry_price']
            size = position['size']
            side = position['side']
            
            if side == "BUY":
                pnl = (current_price - entry_price) * size
            else:  # SELL
                pnl = (entry_price - current_price) * size
            
            # Scale reward (optional)
            reward = pnl / 100.0  # Scale down for stability
            
            return reward
            
        except Exception as e:
            logger.error(f"Error calculating reward for {symbol}: {e}")
            return 0.0
    
    def save(self, filepath: str):
        """Save the model."""
        try:
            torch.save({
                'q_network_state_dict': self.q_network.state_dict(),
                'target_network_state_dict': self.target_network.state_dict(),
                'optimizer_state_dict': self.optimizer.state_dict(),
                'epsilon': self.epsilon,
                'step_count': self.step_count
            }, filepath)
            logger.info(f"Model saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def load(self, filepath: str):
        """Load the model."""
        try:
            checkpoint = torch.load(filepath, map_location='cpu')
            self.q_network.load_state_dict(checkpoint['q_network_state_dict'])
            self.target_network.load_state_dict(checkpoint['target_network_state_dict'])
            self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            self.epsilon = checkpoint.get('epsilon', self.epsilon_min)
            self.step_count = checkpoint.get('step_count', 0)
            logger.info(f"Model loaded from {filepath}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
    
    def get_stats(self) -> dict:
        """Get agent statistics."""
        return {
            'epsilon': self.epsilon,
            'step_count': self.step_count,
            'memory_size': len(self.memory),
            'episode_rewards': self.episode_rewards[-10:] if self.episode_rewards else []
        }