"""
Deep Q-Network (DQN) agent for trading
"""
import numpy as np
import tensorflow as tf
from tensorflow import keras
from collections import deque
import random
import pickle
import os
from typing import Tuple, List, Optional
from loguru import logger

from ..config.settings import settings


class DQNAgent:
    """
    Deep Q-Network agent for reinforcement learning trading
    
    This agent uses a neural network to approximate Q-values for different
    trading actions and learns through experience replay.
    """
    
    def __init__(self, state_size: int, action_size: int = 3, learning_rate: float = 0.001):
        self.state_size = state_size
        self.action_size = action_size
        self.learning_rate = learning_rate
        
        # Hyperparameters
        self.memory_size = settings.ml.memory_size
        self.batch_size = settings.ml.batch_size
        self.epsilon = 1.0  # Exploration rate
        self.epsilon_min = 0.01
        self.epsilon_decay = settings.ml.epsilon_decay
        self.gamma = 0.95  # Discount factor
        self.tau = 0.005  # Soft update parameter
        
        # Experience replay memory
        self.memory = deque(maxlen=self.memory_size)
        
        # Neural networks
        self.q_network = self._build_model()
        self.target_network = self._build_model()
        
        # Initialize target network with same weights
        self.update_target_network()
        
        # Training metrics
        self.training_history = {
            'loss': [],
            'epsilon': [],
            'q_values': []
        }
        
        logger.info(f"DQN Agent initialized with state_size={state_size}, action_size={action_size}")
    
    def _build_model(self) -> keras.Model:
        """Build the neural network model"""
        try:
            model = keras.Sequential([
                keras.layers.Dense(256, activation='relu', input_shape=(self.state_size,)),
                keras.layers.Dropout(0.2),
                keras.layers.Dense(256, activation='relu'),
                keras.layers.Dropout(0.2),
                keras.layers.Dense(128, activation='relu'),
                keras.layers.Dropout(0.1),
                keras.layers.Dense(64, activation='relu'),
                keras.layers.Dense(self.action_size, activation='linear')
            ])
            
            model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=self.learning_rate),
                loss='mse',
                metrics=['mae']
            )
            
            return model
            
        except Exception as e:
            logger.error(f"Error building model: {e}")
            raise
    
    def remember(self, state: np.ndarray, action: int, reward: float, 
                 next_state: np.ndarray, done: bool):
        """Store experience in replay memory"""
        try:
            self.memory.append((state, action, reward, next_state, done))
        except Exception as e:
            logger.error(f"Error storing experience: {e}")
    
    def act(self, state: np.ndarray, training: bool = True) -> int:
        """Choose action using epsilon-greedy policy"""
        try:
            if training and np.random.random() <= self.epsilon:
                return random.randrange(self.action_size)
            
            # Ensure state has correct shape
            if len(state.shape) == 1:
                state = np.expand_dims(state, axis=0)
            
            q_values = self.q_network.predict(state, verbose=0)
            action = np.argmax(q_values[0])
            
            # Store Q-values for analysis
            if len(self.training_history['q_values']) < 1000:
                self.training_history['q_values'].append(q_values[0].tolist())
            
            return int(action)
            
        except Exception as e:
            logger.error(f"Error choosing action: {e}")
            return 0  # Default to hold action
    
    def replay(self) -> Optional[float]:
        """Train the agent on a batch of experiences"""
        try:
            if len(self.memory) < self.batch_size:
                return None
            
            # Sample batch from memory
            batch = random.sample(self.memory, self.batch_size)
            states = np.array([e[0] for e in batch])
            actions = np.array([e[1] for e in batch])
            rewards = np.array([e[2] for e in batch])
            next_states = np.array([e[3] for e in batch])
            dones = np.array([e[4] for e in batch])
            
            # Current Q-values
            current_q_values = self.q_network.predict(states, verbose=0)
            
            # Next Q-values from target network
            next_q_values = self.target_network.predict(next_states, verbose=0)
            
            # Calculate target Q-values
            target_q_values = current_q_values.copy()
            
            for i in range(self.batch_size):
                if dones[i]:
                    target_q_values[i][actions[i]] = rewards[i]
                else:
                    target_q_values[i][actions[i]] = rewards[i] + self.gamma * np.max(next_q_values[i])
            
            # Train the network
            history = self.q_network.fit(
                states, target_q_values,
                batch_size=self.batch_size,
                epochs=1,
                verbose=0
            )
            
            loss = history.history['loss'][0]
            
            # Decay epsilon
            if self.epsilon > self.epsilon_min:
                self.epsilon *= self.epsilon_decay
            
            # Store training metrics
            self.training_history['loss'].append(loss)
            self.training_history['epsilon'].append(self.epsilon)
            
            return loss
            
        except Exception as e:
            logger.error(f"Error during replay: {e}")
            return None
    
    def update_target_network(self):
        """Update target network with soft update"""
        try:
            # Soft update: target = tau * main + (1 - tau) * target
            main_weights = self.q_network.get_weights()
            target_weights = self.target_network.get_weights()
            
            updated_weights = []
            for main_weight, target_weight in zip(main_weights, target_weights):
                updated_weight = self.tau * main_weight + (1 - self.tau) * target_weight
                updated_weights.append(updated_weight)
            
            self.target_network.set_weights(updated_weights)
            
        except Exception as e:
            logger.error(f"Error updating target network: {e}")
    
    def save_model(self, filepath: str):
        """Save the trained model"""
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Save main network
            self.q_network.save(f"{filepath}_main.h5")
            
            # Save target network
            self.target_network.save(f"{filepath}_target.h5")
            
            # Save agent parameters
            agent_params = {
                'state_size': self.state_size,
                'action_size': self.action_size,
                'learning_rate': self.learning_rate,
                'epsilon': self.epsilon,
                'training_history': self.training_history
            }
            
            with open(f"{filepath}_params.pkl", 'wb') as f:
                pickle.dump(agent_params, f)
            
            logger.info(f"Model saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def load_model(self, filepath: str):
        """Load a trained model"""
        try:
            # Load main network
            if os.path.exists(f"{filepath}_main.h5"):
                self.q_network = keras.models.load_model(f"{filepath}_main.h5")
                logger.info("Main network loaded successfully")
            
            # Load target network
            if os.path.exists(f"{filepath}_target.h5"):
                self.target_network = keras.models.load_model(f"{filepath}_target.h5")
                logger.info("Target network loaded successfully")
            
            # Load agent parameters
            if os.path.exists(f"{filepath}_params.pkl"):
                with open(f"{filepath}_params.pkl", 'rb') as f:
                    agent_params = pickle.load(f)
                
                self.epsilon = agent_params.get('epsilon', self.epsilon)
                self.training_history = agent_params.get('training_history', self.training_history)
                
                logger.info("Agent parameters loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
    
    def get_model_summary(self) -> str:
        """Get model architecture summary"""
        try:
            from io import StringIO
            import sys
            
            old_stdout = sys.stdout
            sys.stdout = buffer = StringIO()
            
            self.q_network.summary()
            
            sys.stdout = old_stdout
            summary = buffer.getvalue()
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting model summary: {e}")
            return "Error getting model summary"
    
    def get_training_stats(self) -> dict:
        """Get training statistics"""
        try:
            if not self.training_history['loss']:
                return {}
            
            return {
                'total_training_steps': len(self.training_history['loss']),
                'current_epsilon': self.epsilon,
                'average_loss': np.mean(self.training_history['loss'][-100:]),  # Last 100 steps
                'memory_size': len(self.memory),
                'latest_loss': self.training_history['loss'][-1] if self.training_history['loss'] else 0,
                'loss_trend': np.mean(self.training_history['loss'][-10:]) if len(self.training_history['loss']) >= 10 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting training stats: {e}")
            return {}
    
    def reset_memory(self):
        """Clear experience replay memory"""
        self.memory.clear()
        logger.info("Experience replay memory cleared")
    
    def set_epsilon(self, epsilon: float):
        """Set exploration rate"""
        self.epsilon = max(self.epsilon_min, min(1.0, epsilon))
        logger.info(f"Epsilon set to {self.epsilon}")


class DoubleDQNAgent(DQNAgent):
    """
    Double DQN agent that uses the main network to select actions
    and the target network to evaluate them, reducing overestimation bias.
    """
    
    def replay(self) -> Optional[float]:
        """Train using Double DQN algorithm"""
        try:
            if len(self.memory) < self.batch_size:
                return None
            
            # Sample batch from memory
            batch = random.sample(self.memory, self.batch_size)
            states = np.array([e[0] for e in batch])
            actions = np.array([e[1] for e in batch])
            rewards = np.array([e[2] for e in batch])
            next_states = np.array([e[3] for e in batch])
            dones = np.array([e[4] for e in batch])
            
            # Current Q-values
            current_q_values = self.q_network.predict(states, verbose=0)
            
            # Next Q-values from main network (for action selection)
            next_q_values_main = self.q_network.predict(next_states, verbose=0)
            
            # Next Q-values from target network (for evaluation)
            next_q_values_target = self.target_network.predict(next_states, verbose=0)
            
            # Calculate target Q-values using Double DQN
            target_q_values = current_q_values.copy()
            
            for i in range(self.batch_size):
                if dones[i]:
                    target_q_values[i][actions[i]] = rewards[i]
                else:
                    # Select action using main network
                    best_action = np.argmax(next_q_values_main[i])
                    # Evaluate action using target network
                    target_q_values[i][actions[i]] = rewards[i] + self.gamma * next_q_values_target[i][best_action]
            
            # Train the network
            history = self.q_network.fit(
                states, target_q_values,
                batch_size=self.batch_size,
                epochs=1,
                verbose=0
            )
            
            loss = history.history['loss'][0]
            
            # Decay epsilon
            if self.epsilon > self.epsilon_min:
                self.epsilon *= self.epsilon_decay
            
            # Store training metrics
            self.training_history['loss'].append(loss)
            self.training_history['epsilon'].append(self.epsilon)
            
            return loss
            
        except Exception as e:
            logger.error(f"Error during Double DQN replay: {e}")
            return None