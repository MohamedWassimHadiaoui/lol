"""
Reinforcement learning trainer for the trading bot
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from typing import Dict, List, Optional, Tuple
import os
from datetime import datetime
from loguru import logger

from .trading_environment import TradingEnvironment
from .dqn_agent import DQNAgent, DoubleDQNAgent
from ..config.settings import settings


class RLTrainer:
    """
    Trainer for reinforcement learning trading agent
    
    This class handles the training process, including environment setup,
    agent training, and performance evaluation.
    """
    
    def __init__(self, use_double_dqn: bool = True):
        self.use_double_dqn = use_double_dqn
        self.agent = None
        self.environment = None
        
        # Training parameters
        self.episodes = settings.ml.training_episodes
        self.update_target_frequency = 100  # Update target network every N episodes
        self.save_frequency = 500  # Save model every N episodes
        
        # Training history
        self.training_history = {
            'episode_rewards': [],
            'episode_returns': [],
            'episode_trades': [],
            'episode_win_rates': [],
            'portfolio_values': [],
            'losses': []
        }
        
        # Best model tracking
        self.best_return = -float('inf')
        self.best_model_path = None
        
        logger.info(f"RL Trainer initialized with {'Double DQN' if use_double_dqn else 'DQN'}")
    
    def prepare_training_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Prepare and validate training data"""
        try:
            # Ensure required columns exist
            required_columns = ['open', 'high', 'low', 'close', 'volume']
            if not all(col in data.columns for col in required_columns):
                raise ValueError(f"Data must contain columns: {required_columns}")
            
            # Remove any NaN values
            data = data.dropna()
            
            # Ensure data is sorted by timestamp
            if data.index.name == 'timestamp' or 'timestamp' in data.columns:
                data = data.sort_index() if data.index.name == 'timestamp' else data.sort_values('timestamp')
            
            logger.info(f"Training data prepared: {len(data)} samples")
            return data
            
        except Exception as e:
            logger.error(f"Error preparing training data: {e}")
            raise
    
    def setup_environment(self, data: pd.DataFrame, initial_balance: float = 10000):
        """Setup the trading environment"""
        try:
            self.environment = TradingEnvironment(
                data=data,
                initial_balance=initial_balance,
                transaction_cost=0.001,  # 0.1% transaction cost
                max_position=1.0
            )
            
            # Initialize agent
            state_size = self.environment.observation_space.shape[0]
            action_size = self.environment.action_space.n
            
            if self.use_double_dqn:
                self.agent = DoubleDQNAgent(state_size, action_size)
            else:
                self.agent = DQNAgent(state_size, action_size)
            
            logger.info(f"Environment setup complete. State size: {state_size}, Action size: {action_size}")
            
        except Exception as e:
            logger.error(f"Error setting up environment: {e}")
            raise
    
    def train(self, data: pd.DataFrame, initial_balance: float = 10000, 
              save_path: str = None) -> Dict:
        """Train the RL agent"""
        try:
            # Prepare data and setup environment
            data = self.prepare_training_data(data)
            self.setup_environment(data, initial_balance)
            
            if save_path is None:
                save_path = os.path.join(settings.ml.model_save_path, 
                                       f"dqn_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            logger.info(f"Starting training for {self.episodes} episodes")
            
            for episode in range(self.episodes):
                # Reset environment
                state, _ = self.environment.reset()
                total_reward = 0
                step_count = 0
                
                while True:
                    # Choose action
                    action = self.agent.act(state, training=True)
                    
                    # Take step in environment
                    next_state, reward, terminated, truncated, info = self.environment.step(action)
                    done = terminated or truncated
                    
                    # Store experience
                    self.agent.remember(state, action, reward, next_state, done)
                    
                    # Train agent
                    if len(self.agent.memory) > self.agent.batch_size:
                        loss = self.agent.replay()
                        if loss is not None:
                            self.training_history['losses'].append(loss)
                    
                    state = next_state
                    total_reward += reward
                    step_count += 1
                    
                    if done:
                        break
                
                # Update target network
                if episode % self.update_target_frequency == 0:
                    self.agent.update_target_network()
                
                # Record episode statistics
                portfolio_stats = self.environment.get_portfolio_stats()
                episode_return = info.get('total_return', 0)
                
                self.training_history['episode_rewards'].append(total_reward)
                self.training_history['episode_returns'].append(episode_return)
                self.training_history['episode_trades'].append(portfolio_stats.get('total_trades', 0))
                self.training_history['episode_win_rates'].append(portfolio_stats.get('win_rate', 0))
                self.training_history['portfolio_values'].append(info.get('portfolio_value', initial_balance))
                
                # Save best model
                if episode_return > self.best_return:
                    self.best_return = episode_return
                    self.best_model_path = f"{save_path}_best"
                    self.agent.save_model(self.best_model_path)
                    logger.info(f"New best model saved with return: {episode_return:.4f}")
                
                # Save model periodically
                if episode % self.save_frequency == 0 and episode > 0:
                    checkpoint_path = f"{save_path}_episode_{episode}"
                    self.agent.save_model(checkpoint_path)
                    logger.info(f"Checkpoint saved at episode {episode}")
                
                # Log progress
                if episode % 100 == 0:
                    avg_reward = np.mean(self.training_history['episode_rewards'][-100:])
                    avg_return = np.mean(self.training_history['episode_returns'][-100:])
                    current_epsilon = self.agent.epsilon
                    
                    logger.info(f"Episode {episode}/{self.episodes} - "
                              f"Avg Reward: {avg_reward:.2f}, "
                              f"Avg Return: {avg_return:.4f}, "
                              f"Epsilon: {current_epsilon:.3f}, "
                              f"Memory: {len(self.agent.memory)}")
            
            # Save final model
            final_path = f"{save_path}_final"
            self.agent.save_model(final_path)
            
            # Generate training report
            training_report = self.generate_training_report()
            
            logger.info("Training completed successfully")
            return training_report
            
        except Exception as e:
            logger.error(f"Error during training: {e}")
            raise
    
    def evaluate(self, data: pd.DataFrame, model_path: str, 
                initial_balance: float = 10000, episodes: int = 10) -> Dict:
        """Evaluate a trained model"""
        try:
            # Setup environment
            data = self.prepare_training_data(data)
            self.setup_environment(data, initial_balance)
            
            # Load model
            self.agent.load_model(model_path)
            
            evaluation_results = {
                'episode_returns': [],
                'episode_trades': [],
                'episode_win_rates': [],
                'final_balances': [],
                'portfolio_stats': []
            }
            
            logger.info(f"Evaluating model for {episodes} episodes")
            
            for episode in range(episodes):
                state, _ = self.environment.reset()
                
                while True:
                    # Choose action (no exploration)
                    action = self.agent.act(state, training=False)
                    
                    # Take step
                    next_state, _, terminated, truncated, info = self.environment.step(action)
                    done = terminated or truncated
                    
                    state = next_state
                    
                    if done:
                        break
                
                # Record results
                portfolio_stats = self.environment.get_portfolio_stats()
                evaluation_results['episode_returns'].append(info.get('total_return', 0))
                evaluation_results['episode_trades'].append(portfolio_stats.get('total_trades', 0))
                evaluation_results['episode_win_rates'].append(portfolio_stats.get('win_rate', 0))
                evaluation_results['final_balances'].append(info.get('portfolio_value', initial_balance))
                evaluation_results['portfolio_stats'].append(portfolio_stats)
            
            # Calculate summary statistics
            summary = {
                'avg_return': np.mean(evaluation_results['episode_returns']),
                'std_return': np.std(evaluation_results['episode_returns']),
                'max_return': np.max(evaluation_results['episode_returns']),
                'min_return': np.min(evaluation_results['episode_returns']),
                'avg_trades': np.mean(evaluation_results['episode_trades']),
                'avg_win_rate': np.mean(evaluation_results['episode_win_rates']),
                'sharpe_ratio': self._calculate_sharpe_ratio(evaluation_results['episode_returns']),
                'max_drawdown': self._calculate_max_drawdown(evaluation_results['final_balances']),
                'evaluation_results': evaluation_results
            }
            
            logger.info(f"Evaluation completed. Average return: {summary['avg_return']:.4f}")
            return summary
            
        except Exception as e:
            logger.error(f"Error during evaluation: {e}")
            raise
    
    def _calculate_sharpe_ratio(self, returns: List[float]) -> float:
        """Calculate Sharpe ratio"""
        try:
            if len(returns) < 2:
                return 0.0
            
            returns_array = np.array(returns)
            return np.mean(returns_array) / np.std(returns_array) if np.std(returns_array) > 0 else 0.0
            
        except Exception as e:
            logger.error(f"Error calculating Sharpe ratio: {e}")
            return 0.0
    
    def _calculate_max_drawdown(self, portfolio_values: List[float]) -> float:
        """Calculate maximum drawdown"""
        try:
            if len(portfolio_values) < 2:
                return 0.0
            
            values = np.array(portfolio_values)
            peak = np.maximum.accumulate(values)
            drawdown = (peak - values) / peak
            return np.max(drawdown)
            
        except Exception as e:
            logger.error(f"Error calculating max drawdown: {e}")
            return 0.0
    
    def generate_training_report(self) -> Dict:
        """Generate comprehensive training report"""
        try:
            if not self.training_history['episode_rewards']:
                return {}
            
            report = {
                'training_summary': {
                    'total_episodes': len(self.training_history['episode_rewards']),
                    'best_return': self.best_return,
                    'final_epsilon': self.agent.epsilon if self.agent else 0,
                    'memory_size': len(self.agent.memory) if self.agent else 0
                },
                'performance_metrics': {
                    'avg_reward': np.mean(self.training_history['episode_rewards']),
                    'avg_return': np.mean(self.training_history['episode_returns']),
                    'avg_trades_per_episode': np.mean(self.training_history['episode_trades']),
                    'avg_win_rate': np.mean(self.training_history['episode_win_rates']),
                    'final_portfolio_value': self.training_history['portfolio_values'][-1] if self.training_history['portfolio_values'] else 0
                },
                'training_stability': {
                    'reward_std': np.std(self.training_history['episode_rewards']),
                    'return_std': np.std(self.training_history['episode_returns']),
                    'avg_loss': np.mean(self.training_history['losses']) if self.training_history['losses'] else 0
                },
                'model_info': {
                    'best_model_path': self.best_model_path,
                    'agent_type': 'Double DQN' if self.use_double_dqn else 'DQN',
                    'model_summary': self.agent.get_model_summary() if self.agent else ''
                }
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating training report: {e}")
            return {}
    
    def plot_training_progress(self, save_path: str = None):
        """Plot training progress charts"""
        try:
            if not self.training_history['episode_rewards']:
                logger.warning("No training history to plot")
                return
            
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('Training Progress', fontsize=16)
            
            # Episode rewards
            axes[0, 0].plot(self.training_history['episode_rewards'])
            axes[0, 0].set_title('Episode Rewards')
            axes[0, 0].set_xlabel('Episode')
            axes[0, 0].set_ylabel('Reward')
            
            # Episode returns
            axes[0, 1].plot(self.training_history['episode_returns'])
            axes[0, 1].set_title('Episode Returns')
            axes[0, 1].set_xlabel('Episode')
            axes[0, 1].set_ylabel('Return')
            
            # Portfolio values
            axes[1, 0].plot(self.training_history['portfolio_values'])
            axes[1, 0].set_title('Portfolio Value')
            axes[1, 0].set_xlabel('Episode')
            axes[1, 0].set_ylabel('Value')
            
            # Win rates
            axes[1, 1].plot(self.training_history['episode_win_rates'])
            axes[1, 1].set_title('Win Rate')
            axes[1, 1].set_xlabel('Episode')
            axes[1, 1].set_ylabel('Win Rate')
            
            plt.tight_layout()
            
            if save_path:
                plt.savefig(save_path)
                logger.info(f"Training progress plot saved to {save_path}")
            else:
                plt.show()
            
        except Exception as e:
            logger.error(f"Error plotting training progress: {e}")
    
    def save_training_history(self, filepath: str):
        """Save training history to file"""
        try:
            import json
            
            # Convert numpy arrays to lists for JSON serialization
            history_to_save = {}
            for key, value in self.training_history.items():
                if isinstance(value, list):
                    history_to_save[key] = value
                else:
                    history_to_save[key] = list(value) if hasattr(value, '__iter__') else value
            
            with open(filepath, 'w') as f:
                json.dump(history_to_save, f, indent=2)
            
            logger.info(f"Training history saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Error saving training history: {e}")
    
    def load_training_history(self, filepath: str):
        """Load training history from file"""
        try:
            import json
            
            with open(filepath, 'r') as f:
                self.training_history = json.load(f)
            
            logger.info(f"Training history loaded from {filepath}")
            
        except Exception as e:
            logger.error(f"Error loading training history: {e}")