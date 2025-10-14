"""
Replay Buffer
Experience replay buffer for DQN training
"""

import numpy as np
from collections import deque
from typing import Tuple, List
import random


class ReplayBuffer:
    """Experience replay buffer for reinforcement learning"""
    
    def __init__(self, max_size: int = 10000):
        """
        Initialize replay buffer
        
        Args:
            max_size: Maximum buffer size
        """
        self.buffer = deque(maxlen=max_size)
        self.max_size = max_size
    
    def add(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ) -> None:
        """
        Add experience to buffer
        
        Args:
            state: Current state
            action: Action taken
            reward: Reward received
            next_state: Next state
            done: Episode done flag
        """
        experience = (state, action, reward, next_state, done)
        self.buffer.append(experience)
    
    def sample(self, batch_size: int) -> Tuple[np.ndarray, ...]:
        """
        Sample random batch from buffer
        
        Args:
            batch_size: Batch size
            
        Returns:
            Tuple of (states, actions, rewards, next_states, dones)
        """
        batch = random.sample(self.buffer, min(batch_size, len(self.buffer)))
        
        states = np.array([exp[0] for exp in batch])
        actions = np.array([exp[1] for exp in batch])
        rewards = np.array([exp[2] for exp in batch])
        next_states = np.array([exp[3] for exp in batch])
        dones = np.array([exp[4] for exp in batch], dtype=np.float32)
        
        return states, actions, rewards, next_states, dones
    
    def __len__(self) -> int:
        """Get buffer size"""
        return len(self.buffer)
    
    def clear(self) -> None:
        """Clear buffer"""
        self.buffer.clear()
