"""
Deep Q-Network (DQN) Agent
Reinforcement learning agent for trading decisions
"""

import numpy as np
import tensorflow as tf
from tensorflow import keras
from keras import layers
from typing import Dict, Any, Optional, Tuple
import os
from pathlib import Path

from .replay_buffer import ReplayBuffer
from ..utils.logger import get_logger


class DQNAgent:
    """Deep Q-Network agent for trading"""
    
    # Action space
    ACTION_HOLD = 0
    ACTION_BUY = 1
    ACTION_SELL = 2
    
    def __init__(self, state_size: int, config: Dict[str, Any]):
        """
        Initialize DQN agent
        
        Args:
            state_size: Size of state vector
            config: RL configuration
        """
        self.state_size = state_size
        self.action_size = 3  # Hold, Buy, Sell
        self.config = config
        self.logger = get_logger()
        
        # Hyperparameters
        self.learning_rate = config.get('learning_rate', 0.001)
        self.gamma = config.get('gamma', 0.95)  # Discount factor
        self.epsilon = config.get('epsilon_start', 1.0)  # Exploration rate
        self.epsilon_min = config.get('epsilon_end', 0.01)
        self.epsilon_decay = config.get('epsilon_decay', 0.995)
        self.batch_size = config.get('batch_size', 32)
        self.target_update_freq = config.get('target_update_freq', 10)
        self.training_freq = config.get('training_freq', 4)
        
        # Memory
        memory_size = config.get('memory_size', 10000)
        self.memory = ReplayBuffer(memory_size)
        
        # Networks
        self.model = self._build_model()
        self.target_model = self._build_model()
        self.update_target_model()
        
        # Training tracking
        self.train_step = 0
        self.episode = 0
        
        self.logger.rl("DQN Agent initialized")
    
    def _build_model(self) -> keras.Model:
        """
        Build neural network model
        
        Returns:
            Keras model
        """
        model = keras.Sequential([
            layers.Dense(128, activation='relu', input_shape=(self.state_size,)),
            layers.Dropout(0.2),
            layers.Dense(128, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(64, activation='relu'),
            layers.Dense(self.action_size, activation='linear')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=self.learning_rate),
            loss='mse'
        )
        
        return model
    
    def update_target_model(self) -> None:
        """Update target network with main network weights"""
        self.target_model.set_weights(self.model.get_weights())
        self.logger.rl("Target model updated")
    
    def get_action(self, state: np.ndarray, training: bool = True) -> int:
        """
        Get action using epsilon-greedy policy
        
        Args:
            state: Current state
            training: Whether in training mode
            
        Returns:
            Action (0=hold, 1=buy, 2=sell)
        """
        # Exploration vs exploitation
        if training and np.random.random() < self.epsilon:
            action = np.random.randint(0, self.action_size)
            return action
        
        # Predict Q-values
        state = np.reshape(state, [1, self.state_size])
        q_values = self.model.predict(state, verbose=0)[0]
        
        # Choose best action
        action = np.argmax(q_values)
        return action
    
    def remember(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool
    ) -> None:
        """
        Store experience in replay buffer
        
        Args:
            state: Current state
            action: Action taken
            reward: Reward received
            next_state: Next state
            done: Episode done flag
        """
        self.memory.add(state, action, reward, next_state, done)
    
    def train(self) -> Optional[float]:
        """
        Train the model using experience replay
        
        Returns:
            Training loss or None
        """
        if len(self.memory) < self.batch_size:
            return None
        
        # Sample from memory
        states, actions, rewards, next_states, dones = self.memory.sample(self.batch_size)
        
        # Predict Q-values for current states
        current_q_values = self.model.predict(states, verbose=0)
        
        # Predict Q-values for next states using target network
        next_q_values = self.target_model.predict(next_states, verbose=0)
        
        # Update Q-values with Bellman equation
        for i in range(self.batch_size):
            if dones[i]:
                current_q_values[i][actions[i]] = rewards[i]
            else:
                current_q_values[i][actions[i]] = rewards[i] + self.gamma * np.max(next_q_values[i])
        
        # Train model
        history = self.model.fit(states, current_q_values, epochs=1, verbose=0)
        loss = history.history['loss'][0]
        
        # Decay epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        self.train_step += 1
        
        # Update target network periodically
        if self.train_step % self.target_update_freq == 0:
            self.update_target_model()
        
        return loss
    
    def calculate_reward(
        self,
        action: int,
        entry_price: float,
        exit_price: float,
        position_open: bool,
        balance_change: float
    ) -> float:
        """
        Calculate reward for an action
        
        Args:
            action: Action taken
            entry_price: Entry price
            exit_price: Exit/current price
            position_open: Whether position is open
            balance_change: Change in balance
            
        Returns:
            Reward value
        """
        reward = 0.0
        
        # Reward based on balance change
        if balance_change > 0:
            reward = balance_change * 100  # Scale up profit reward
        elif balance_change < 0:
            reward = balance_change * 150  # Penalize losses more heavily
        
        # Small penalty for holding to encourage action
        if action == self.ACTION_HOLD:
            reward -= 0.01
        
        # Bonus for profitable trades
        if not position_open and balance_change > 0:
            profit_pct = balance_change / entry_price if entry_price > 0 else 0
            reward += profit_pct * 50  # Bonus based on profit percentage
        
        return reward
    
    def save(self, filepath: str) -> None:
        """
        Save model to file
        
        Args:
            filepath: Path to save model
        """
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        self.model.save(filepath)
        self.logger.rl(f"Model saved to {filepath}")
    
    def load(self, filepath: str) -> bool:
        """
        Load model from file
        
        Args:
            filepath: Path to model file
            
        Returns:
            True if successful
        """
        if not os.path.exists(filepath):
            self.logger.warning(f"Model file not found: {filepath}")
            return False
        
        try:
            self.model = keras.models.load_model(filepath)
            self.update_target_model()
            self.logger.rl(f"Model loaded from {filepath}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            return False
    
    def get_state_from_data(self, data: Dict[str, Any], position_info: Dict[str, Any]) -> np.ndarray:
        """
        Convert market data and position info to state vector
        
        Args:
            data: Market data dictionary
            position_info: Current position information
            
        Returns:
            State vector
        """
        # Extract features from data
        features = []
        
        # Price features (normalized)
        close_price = data.get('close', 0)
        features.extend([
            data.get('open', 0) / close_price if close_price > 0 else 1,
            data.get('high', 0) / close_price if close_price > 0 else 1,
            data.get('low', 0) / close_price if close_price > 0 else 1,
        ])
        
        # Technical indicators (already normalized to 0-100 or similar ranges)
        features.extend([
            data.get('rsi', 50) / 100,
            data.get('macd', 0),
            data.get('macd_signal', 0),
            data.get('macd_histogram', 0),
        ])
        
        # Bollinger Bands (normalized)
        bb_position = 0.5
        bb_upper = data.get('bb_upper', 0)
        bb_lower = data.get('bb_lower', 0)
        if bb_upper > bb_lower:
            bb_position = (close_price - bb_lower) / (bb_upper - bb_lower)
        features.append(bb_position)
        
        # Moving averages (normalized)
        features.extend([
            data.get('ema_9', close_price) / close_price if close_price > 0 else 1,
            data.get('ema_21', close_price) / close_price if close_price > 0 else 1,
            data.get('sma_50', close_price) / close_price if close_price > 0 else 1,
        ])
        
        # Volume (log normalized)
        volume = data.get('volume', 1)
        features.append(np.log(volume) / 10 if volume > 0 else 0)
        
        # Position information
        features.extend([
            1.0 if position_info.get('is_open', False) else 0.0,
            position_info.get('side', 0),  # 1 for long, -1 for short, 0 for none
            position_info.get('unrealized_pnl', 0) / 1000,  # Normalized PnL
        ])
        
        state = np.array(features, dtype=np.float32)
        
        # Ensure state size matches
        if len(state) != self.state_size:
            self.logger.warning(f"State size mismatch: expected {self.state_size}, got {len(state)}")
            # Pad or truncate
            if len(state) < self.state_size:
                state = np.pad(state, (0, self.state_size - len(state)))
            else:
                state = state[:self.state_size]
        
        return state
