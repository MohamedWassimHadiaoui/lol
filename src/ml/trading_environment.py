"""
Trading environment for reinforcement learning
"""
import numpy as np
import pandas as pd
import gymnasium as gym
from gymnasium import spaces
from typing import Dict, Tuple, Any, Optional
from loguru import logger

from ..utils.technical_indicators import TechnicalIndicators


class TradingEnvironment(gym.Env):
    """
    Custom trading environment for reinforcement learning
    
    This environment simulates trading with market data and provides
    rewards based on trading performance.
    """
    
    def __init__(self, data: pd.DataFrame, initial_balance: float = 10000,
                 transaction_cost: float = 0.001, max_position: float = 1.0):
        super().__init__()
        
        self.data = data.copy()
        self.initial_balance = initial_balance
        self.transaction_cost = transaction_cost
        self.max_position = max_position
        
        # Current state
        self.current_step = 0
        self.balance = initial_balance
        self.position = 0.0  # Current position (-1 to 1, where -1 is full short, 1 is full long)
        self.entry_price = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        
        # Environment parameters
        self.lookback_window = 20
        self.max_steps = len(data) - self.lookback_window - 1
        
        # Calculate technical indicators
        self.indicators = TechnicalIndicators.calculate_all_indicators(data)
        
        # Action space: 0=Hold, 1=Buy, 2=Sell
        self.action_space = spaces.Discrete(3)
        
        # Observation space: OHLCV + technical indicators
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, 
            shape=(self._get_observation_size(),), dtype=np.float32
        )
        
        # Performance tracking
        self.episode_rewards = []
        self.episode_returns = []
        self.trade_history = []
        
        logger.info(f"Trading environment initialized with {len(data)} data points")
    
    def _get_observation_size(self) -> int:
        """Calculate the size of the observation space"""
        # OHLCV (5) + RSI (1) + MACD (3) + BB (3) + EMA (2) + SMA (2) + Stoch (2) + ATR (1) + position info (3)
        return self.lookback_window * 5 + 13 + 3  # 113 features total
    
    def reset(self, seed: Optional[int] = None) -> Tuple[np.ndarray, Dict]:
        """Reset the environment to initial state"""
        super().reset(seed=seed)
        
        self.current_step = self.lookback_window
        self.balance = self.initial_balance
        self.position = 0.0
        self.entry_price = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        self.trade_history = []
        
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, info
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """Execute one step in the environment"""
        try:
            # Get current price
            current_price = self.data['close'].iloc[self.current_step]
            
            # Execute action
            reward = self._execute_action(action, current_price)
            
            # Move to next step
            self.current_step += 1
            
            # Check if episode is done
            terminated = self.current_step >= self.max_steps
            truncated = self.balance <= self.initial_balance * 0.1  # Stop if balance drops too low
            
            # Get next observation
            observation = self._get_observation() if not (terminated or truncated) else np.zeros(self.observation_space.shape)
            
            # Get info
            info = self._get_info()
            
            return observation, reward, terminated, truncated, info
            
        except Exception as e:
            logger.error(f"Error in environment step: {e}")
            return np.zeros(self.observation_space.shape), -1.0, True, False, {}
    
    def _execute_action(self, action: int, current_price: float) -> float:
        """Execute trading action and return reward"""
        try:
            reward = 0.0
            old_position = self.position
            
            # Action mapping: 0=Hold, 1=Buy, 2=Sell
            if action == 1:  # Buy
                if self.position < self.max_position:
                    # Calculate position size (for simplicity, use fixed size)
                    position_change = min(0.5, self.max_position - self.position)
                    self.position += position_change
                    
                    # Calculate transaction cost
                    cost = position_change * current_price * self.transaction_cost
                    self.balance -= cost
                    
                    # Update entry price (weighted average)
                    if old_position <= 0:
                        self.entry_price = current_price
                    else:
                        total_position = old_position + position_change
                        self.entry_price = (old_position * self.entry_price + position_change * current_price) / total_position
                    
                    self.total_trades += 1
                    
            elif action == 2:  # Sell
                if self.position > -self.max_position:
                    # Calculate position size
                    position_change = min(0.5, self.position + self.max_position)
                    self.position -= position_change
                    
                    # Calculate transaction cost
                    cost = position_change * current_price * self.transaction_cost
                    self.balance -= cost
                    
                    # Calculate profit/loss if closing position
                    if old_position > 0 and self.position <= 0:
                        pnl = position_change * (current_price - self.entry_price)
                        self.balance += pnl
                        if pnl > 0:
                            self.winning_trades += 1
                        
                        # Record trade
                        self.trade_history.append({
                            'entry_price': self.entry_price,
                            'exit_price': current_price,
                            'pnl': pnl,
                            'position_size': position_change
                        })
                    
                    # Update entry price for short positions
                    if self.position < 0:
                        if old_position >= 0:
                            self.entry_price = current_price
                        else:
                            total_position = abs(old_position) + position_change
                            self.entry_price = (abs(old_position) * self.entry_price + position_change * current_price) / total_position
                    
                    self.total_trades += 1
            
            # Calculate unrealized PnL
            if self.position != 0:
                if self.position > 0:  # Long position
                    unrealized_pnl = self.position * (current_price - self.entry_price)
                else:  # Short position
                    unrealized_pnl = abs(self.position) * (self.entry_price - current_price)
            else:
                unrealized_pnl = 0
            
            # Calculate reward
            reward = self._calculate_reward(action, current_price, unrealized_pnl)
            
            return reward
            
        except Exception as e:
            logger.error(f"Error executing action: {e}")
            return -1.0
    
    def _calculate_reward(self, action: int, current_price: float, unrealized_pnl: float) -> float:
        """Calculate reward for the current action"""
        try:
            reward = 0.0
            
            # Base reward from unrealized PnL
            portfolio_value = self.balance + unrealized_pnl
            return_rate = (portfolio_value - self.initial_balance) / self.initial_balance
            reward += return_rate * 100  # Scale reward
            
            # Penalty for excessive trading
            if action != 0:  # Non-hold action
                reward -= 0.1  # Small penalty for trading
            
            # Bonus for profitable trades
            if len(self.trade_history) > 0:
                last_trade = self.trade_history[-1]
                if last_trade['pnl'] > 0:
                    reward += 1.0  # Bonus for profitable trade
                else:
                    reward -= 0.5  # Penalty for losing trade
            
            # Risk-adjusted reward (Sharpe ratio approximation)
            if len(self.episode_returns) > 10:
                returns = np.array(self.episode_returns[-10:])
                if np.std(returns) > 0:
                    sharpe_ratio = np.mean(returns) / np.std(returns)
                    reward += sharpe_ratio * 0.1
            
            # Penalty for large drawdowns
            current_value = self.balance + unrealized_pnl
            drawdown = (self.initial_balance - current_value) / self.initial_balance
            if drawdown > 0.1:  # More than 10% drawdown
                reward -= drawdown * 5
            
            return reward
            
        except Exception as e:
            logger.error(f"Error calculating reward: {e}")
            return -1.0
    
    def _get_observation(self) -> np.ndarray:
        """Get current observation state"""
        try:
            if self.current_step < self.lookback_window:
                return np.zeros(self.observation_space.shape)
            
            # Get price data for lookback window
            start_idx = self.current_step - self.lookback_window
            end_idx = self.current_step
            
            price_data = self.data.iloc[start_idx:end_idx][['open', 'high', 'low', 'close', 'volume']].values
            price_features = price_data.flatten()
            
            # Normalize price data
            current_price = self.data['close'].iloc[self.current_step - 1]
            price_features = price_features / current_price
            
            # Get technical indicators
            indicators_features = []
            
            # RSI
            rsi = self.indicators.get('rsi', pd.Series())
            if not rsi.empty and self.current_step - 1 < len(rsi):
                indicators_features.append(rsi.iloc[self.current_step - 1] / 100.0)
            else:
                indicators_features.append(0.5)
            
            # MACD
            macd = self.indicators.get('macd', {})
            if macd:
                macd_line = macd.get('macd', pd.Series())
                macd_signal = macd.get('signal', pd.Series())
                macd_hist = macd.get('histogram', pd.Series())
                
                if (not macd_line.empty and not macd_signal.empty and not macd_hist.empty and
                    self.current_step - 1 < len(macd_line)):
                    indicators_features.extend([
                        macd_line.iloc[self.current_step - 1] / current_price,
                        macd_signal.iloc[self.current_step - 1] / current_price,
                        macd_hist.iloc[self.current_step - 1] / current_price
                    ])
                else:
                    indicators_features.extend([0.0, 0.0, 0.0])
            else:
                indicators_features.extend([0.0, 0.0, 0.0])
            
            # Bollinger Bands
            bb = self.indicators.get('bb', {})
            if bb:
                bb_upper = bb.get('upper', pd.Series())
                bb_middle = bb.get('middle', pd.Series())
                bb_lower = bb.get('lower', pd.Series())
                
                if (not bb_upper.empty and not bb_middle.empty and not bb_lower.empty and
                    self.current_step - 1 < len(bb_upper)):
                    indicators_features.extend([
                        bb_upper.iloc[self.current_step - 1] / current_price,
                        bb_middle.iloc[self.current_step - 1] / current_price,
                        bb_lower.iloc[self.current_step - 1] / current_price
                    ])
                else:
                    indicators_features.extend([1.02, 1.0, 0.98])
            else:
                indicators_features.extend([1.02, 1.0, 0.98])
            
            # EMAs
            ema_12 = self.indicators.get('ema_12', pd.Series())
            ema_26 = self.indicators.get('ema_26', pd.Series())
            
            if not ema_12.empty and self.current_step - 1 < len(ema_12):
                indicators_features.append(ema_12.iloc[self.current_step - 1] / current_price)
            else:
                indicators_features.append(1.0)
                
            if not ema_26.empty and self.current_step - 1 < len(ema_26):
                indicators_features.append(ema_26.iloc[self.current_step - 1] / current_price)
            else:
                indicators_features.append(1.0)
            
            # SMAs
            sma_20 = self.indicators.get('sma_20', pd.Series())
            sma_50 = self.indicators.get('sma_50', pd.Series())
            
            if not sma_20.empty and self.current_step - 1 < len(sma_20):
                indicators_features.append(sma_20.iloc[self.current_step - 1] / current_price)
            else:
                indicators_features.append(1.0)
                
            if not sma_50.empty and self.current_step - 1 < len(sma_50):
                indicators_features.append(sma_50.iloc[self.current_step - 1] / current_price)
            else:
                indicators_features.append(1.0)
            
            # Stochastic
            stoch = self.indicators.get('stoch', {})
            if stoch:
                stoch_k = stoch.get('k', pd.Series())
                stoch_d = stoch.get('d', pd.Series())
                
                if not stoch_k.empty and self.current_step - 1 < len(stoch_k):
                    indicators_features.append(stoch_k.iloc[self.current_step - 1] / 100.0)
                else:
                    indicators_features.append(0.5)
                    
                if not stoch_d.empty and self.current_step - 1 < len(stoch_d):
                    indicators_features.append(stoch_d.iloc[self.current_step - 1] / 100.0)
                else:
                    indicators_features.append(0.5)
            else:
                indicators_features.extend([0.5, 0.5])
            
            # ATR
            atr = self.indicators.get('atr', pd.Series())
            if not atr.empty and self.current_step - 1 < len(atr):
                indicators_features.append(atr.iloc[self.current_step - 1] / current_price)
            else:
                indicators_features.append(0.02)
            
            # Position information
            position_features = [
                self.position,  # Current position
                self.balance / self.initial_balance,  # Balance ratio
                (current_price - self.entry_price) / current_price if self.entry_price > 0 else 0.0  # Unrealized return
            ]
            
            # Combine all features
            observation = np.concatenate([price_features, indicators_features, position_features])
            
            # Ensure observation has correct shape
            if len(observation) != self.observation_space.shape[0]:
                # Pad or truncate to correct size
                if len(observation) < self.observation_space.shape[0]:
                    observation = np.pad(observation, (0, self.observation_space.shape[0] - len(observation)))
                else:
                    observation = observation[:self.observation_space.shape[0]]
            
            return observation.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Error getting observation: {e}")
            return np.zeros(self.observation_space.shape, dtype=np.float32)
    
    def _get_info(self) -> Dict:
        """Get additional information about current state"""
        try:
            current_price = self.data['close'].iloc[self.current_step - 1] if self.current_step > 0 else 0
            
            # Calculate unrealized PnL
            if self.position != 0:
                if self.position > 0:
                    unrealized_pnl = self.position * (current_price - self.entry_price)
                else:
                    unrealized_pnl = abs(self.position) * (self.entry_price - current_price)
            else:
                unrealized_pnl = 0
            
            portfolio_value = self.balance + unrealized_pnl
            
            return {
                'step': self.current_step,
                'balance': self.balance,
                'position': self.position,
                'current_price': current_price,
                'portfolio_value': portfolio_value,
                'total_return': (portfolio_value - self.initial_balance) / self.initial_balance,
                'total_trades': self.total_trades,
                'winning_trades': self.winning_trades,
                'win_rate': self.winning_trades / max(self.total_trades, 1),
                'unrealized_pnl': unrealized_pnl
            }
            
        except Exception as e:
            logger.error(f"Error getting info: {e}")
            return {}
    
    def render(self, mode: str = 'human'):
        """Render the environment (optional)"""
        if mode == 'human':
            info = self._get_info()
            print(f"Step: {info['step']}, Balance: ${info['balance']:.2f}, "
                  f"Position: {info['position']:.2f}, Portfolio: ${info['portfolio_value']:.2f}, "
                  f"Return: {info['total_return']:.2%}")
    
    def get_portfolio_stats(self) -> Dict:
        """Get comprehensive portfolio statistics"""
        try:
            if not self.trade_history:
                return {}
            
            trades_df = pd.DataFrame(self.trade_history)
            
            # Calculate statistics
            total_trades = len(trades_df)
            winning_trades = len(trades_df[trades_df['pnl'] > 0])
            losing_trades = len(trades_df[trades_df['pnl'] <= 0])
            
            win_rate = winning_trades / total_trades if total_trades > 0 else 0
            
            avg_win = trades_df[trades_df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
            avg_loss = trades_df[trades_df['pnl'] <= 0]['pnl'].mean() if losing_trades > 0 else 0
            
            profit_factor = abs(avg_win * winning_trades / (avg_loss * losing_trades)) if avg_loss != 0 else float('inf')
            
            total_pnl = trades_df['pnl'].sum()
            max_win = trades_df['pnl'].max()
            max_loss = trades_df['pnl'].min()
            
            return {
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'win_rate': win_rate,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'profit_factor': profit_factor,
                'total_pnl': total_pnl,
                'max_win': max_win,
                'max_loss': max_loss,
                'final_balance': self.balance
            }
            
        except Exception as e:
            logger.error(f"Error calculating portfolio stats: {e}")
            return {}