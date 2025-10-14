"""
Performance monitoring and metrics collection
"""
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from collections import deque
import pandas as pd
from loguru import logger

from ..config.settings import settings


@dataclass
class TradeMetrics:
    """Trade execution metrics"""
    timestamp: datetime
    trade_id: str
    symbol: str
    side: str
    size: float
    entry_price: float
    exit_price: Optional[float] = None
    pnl: Optional[float] = None
    duration: Optional[timedelta] = None
    strategy: Optional[str] = None
    confidence: Optional[float] = None


@dataclass
class PerformanceSnapshot:
    """Performance snapshot at a point in time"""
    timestamp: datetime
    balance: float
    unrealized_pnl: float
    realized_pnl: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_win: float
    avg_loss: float
    max_drawdown: float
    sharpe_ratio: float
    open_positions: int


class PerformanceMonitor:
    """
    Performance monitoring and metrics collection system
    
    This class tracks trading performance, calculates metrics,
    and provides real-time monitoring capabilities.
    """
    
    def __init__(self, max_history_size: int = 10000):
        self.max_history_size = max_history_size
        
        # Trade history
        self.trade_history: deque = deque(maxlen=max_history_size)
        self.performance_snapshots: deque = deque(maxlen=max_history_size)
        
        # Real-time metrics
        self.current_balance = 0.0
        self.initial_balance = 0.0
        self.peak_balance = 0.0
        self.total_pnl = 0.0
        self.unrealized_pnl = 0.0
        
        # Performance tracking
        self.session_start = datetime.now()
        self.last_snapshot = None
        
        # Metrics cache
        self.metrics_cache = {}
        self.cache_expiry = datetime.now()
        self.cache_duration = timedelta(seconds=30)
        
        logger.info("Performance Monitor initialized")
    
    def set_initial_balance(self, balance: float):
        """Set initial balance for performance calculations"""
        self.initial_balance = balance
        self.current_balance = balance
        self.peak_balance = balance
        logger.info(f"Initial balance set to ${balance:,.2f}")
    
    def record_trade(self, trade_metrics: TradeMetrics):
        """Record a completed trade"""
        try:
            self.trade_history.append(trade_metrics)
            
            # Update running totals
            if trade_metrics.pnl is not None:
                self.total_pnl += trade_metrics.pnl
                self.current_balance += trade_metrics.pnl
                
                # Update peak balance
                if self.current_balance > self.peak_balance:
                    self.peak_balance = self.current_balance
            
            # Clear metrics cache
            self._clear_cache()
            
            logger.info(f"Trade recorded: {trade_metrics.trade_id} PnL: ${trade_metrics.pnl:.2f}")
            
        except Exception as e:
            logger.error(f"Error recording trade: {e}")
    
    def update_unrealized_pnl(self, unrealized_pnl: float):
        """Update unrealized PnL from open positions"""
        try:
            self.unrealized_pnl = unrealized_pnl
            self._clear_cache()
        except Exception as e:
            logger.error(f"Error updating unrealized PnL: {e}")
    
    def take_performance_snapshot(self) -> PerformanceSnapshot:
        """Take a performance snapshot"""
        try:
            metrics = self.get_performance_metrics()
            
            snapshot = PerformanceSnapshot(
                timestamp=datetime.now(),
                balance=self.current_balance,
                unrealized_pnl=self.unrealized_pnl,
                realized_pnl=self.total_pnl,
                total_trades=metrics['total_trades'],
                winning_trades=metrics['winning_trades'],
                losing_trades=metrics['losing_trades'],
                win_rate=metrics['win_rate'],
                avg_win=metrics['avg_win'],
                avg_loss=metrics['avg_loss'],
                max_drawdown=metrics['max_drawdown'],
                sharpe_ratio=metrics['sharpe_ratio'],
                open_positions=metrics.get('open_positions', 0)
            )
            
            self.performance_snapshots.append(snapshot)
            self.last_snapshot = snapshot
            
            return snapshot
            
        except Exception as e:
            logger.error(f"Error taking performance snapshot: {e}")
            return None
    
    def get_performance_metrics(self) -> Dict:
        """Get comprehensive performance metrics"""
        try:
            # Check cache
            if datetime.now() < self.cache_expiry and self.metrics_cache:
                return self.metrics_cache
            
            if not self.trade_history:
                return self._get_empty_metrics()
            
            # Convert to DataFrame for easier analysis
            trades_data = []
            for trade in self.trade_history:
                if trade.pnl is not None:
                    trades_data.append({
                        'timestamp': trade.timestamp,
                        'pnl': trade.pnl,
                        'duration': trade.duration.total_seconds() if trade.duration else 0,
                        'strategy': trade.strategy,
                        'confidence': trade.confidence
                    })
            
            if not trades_data:
                return self._get_empty_metrics()
            
            df = pd.DataFrame(trades_data)
            
            # Basic metrics
            total_trades = len(df)
            winning_trades = len(df[df['pnl'] > 0])
            losing_trades = len(df[df['pnl'] <= 0])
            win_rate = winning_trades / total_trades if total_trades > 0 else 0
            
            # PnL metrics
            total_pnl = df['pnl'].sum()
            avg_win = df[df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
            avg_loss = df[df['pnl'] <= 0]['pnl'].mean() if losing_trades > 0 else 0
            max_win = df['pnl'].max()
            max_loss = df['pnl'].min()
            
            # Risk metrics
            portfolio_value = self.current_balance + self.unrealized_pnl
            total_return = (portfolio_value - self.initial_balance) / self.initial_balance if self.initial_balance > 0 else 0
            max_drawdown = (self.peak_balance - self.current_balance) / self.peak_balance if self.peak_balance > 0 else 0
            
            # Sharpe ratio (simplified)
            returns = df['pnl'] / self.initial_balance if self.initial_balance > 0 else pd.Series([0])
            sharpe_ratio = returns.mean() / returns.std() if returns.std() > 0 else 0
            
            # Profit factor
            gross_profit = df[df['pnl'] > 0]['pnl'].sum() if winning_trades > 0 else 0
            gross_loss = abs(df[df['pnl'] <= 0]['pnl'].sum()) if losing_trades > 0 else 1
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
            
            # Time-based metrics
            session_duration = datetime.now() - self.session_start
            avg_trade_duration = df['duration'].mean() if 'duration' in df.columns else 0
            
            # Strategy performance
            strategy_performance = {}
            if 'strategy' in df.columns:
                for strategy in df['strategy'].unique():
                    if pd.notna(strategy):
                        strategy_df = df[df['strategy'] == strategy]
                        strategy_performance[strategy] = {
                            'trades': len(strategy_df),
                            'win_rate': len(strategy_df[strategy_df['pnl'] > 0]) / len(strategy_df),
                            'total_pnl': strategy_df['pnl'].sum(),
                            'avg_pnl': strategy_df['pnl'].mean()
                        }
            
            # Recent performance (last 20 trades)
            recent_trades = df.tail(20) if len(df) >= 20 else df
            recent_win_rate = len(recent_trades[recent_trades['pnl'] > 0]) / len(recent_trades) if len(recent_trades) > 0 else 0
            recent_pnl = recent_trades['pnl'].sum()
            
            metrics = {
                # Basic metrics
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'win_rate': win_rate,
                
                # PnL metrics
                'total_pnl': total_pnl,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'max_win': max_win,
                'max_loss': max_loss,
                'profit_factor': profit_factor,
                
                # Portfolio metrics
                'current_balance': self.current_balance,
                'portfolio_value': portfolio_value,
                'unrealized_pnl': self.unrealized_pnl,
                'total_return': total_return,
                'max_drawdown': max_drawdown,
                'peak_balance': self.peak_balance,
                
                # Risk metrics
                'sharpe_ratio': sharpe_ratio,
                
                # Time metrics
                'session_duration': session_duration.total_seconds(),
                'avg_trade_duration': avg_trade_duration,
                
                # Strategy performance
                'strategy_performance': strategy_performance,
                
                # Recent performance
                'recent_win_rate': recent_win_rate,
                'recent_pnl': recent_pnl,
                
                # Timestamps
                'last_updated': datetime.now(),
                'session_start': self.session_start
            }
            
            # Cache the results
            self.metrics_cache = metrics
            self.cache_expiry = datetime.now() + self.cache_duration
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating performance metrics: {e}")
            return self._get_empty_metrics()
    
    def _get_empty_metrics(self) -> Dict:
        """Get empty metrics structure"""
        return {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0.0,
            'total_pnl': 0.0,
            'avg_win': 0.0,
            'avg_loss': 0.0,
            'max_win': 0.0,
            'max_loss': 0.0,
            'profit_factor': 0.0,
            'current_balance': self.current_balance,
            'portfolio_value': self.current_balance + self.unrealized_pnl,
            'unrealized_pnl': self.unrealized_pnl,
            'total_return': 0.0,
            'max_drawdown': 0.0,
            'peak_balance': self.peak_balance,
            'sharpe_ratio': 0.0,
            'session_duration': (datetime.now() - self.session_start).total_seconds(),
            'avg_trade_duration': 0.0,
            'strategy_performance': {},
            'recent_win_rate': 0.0,
            'recent_pnl': 0.0,
            'last_updated': datetime.now(),
            'session_start': self.session_start
        }
    
    def _clear_cache(self):
        """Clear metrics cache"""
        self.cache_expiry = datetime.now()
    
    def get_trade_history_df(self) -> pd.DataFrame:
        """Get trade history as DataFrame"""
        try:
            if not self.trade_history:
                return pd.DataFrame()
            
            trades_data = []
            for trade in self.trade_history:
                trades_data.append(asdict(trade))
            
            return pd.DataFrame(trades_data)
            
        except Exception as e:
            logger.error(f"Error creating trade history DataFrame: {e}")
            return pd.DataFrame()
    
    def get_performance_snapshots_df(self) -> pd.DataFrame:
        """Get performance snapshots as DataFrame"""
        try:
            if not self.performance_snapshots:
                return pd.DataFrame()
            
            snapshots_data = []
            for snapshot in self.performance_snapshots:
                snapshots_data.append(asdict(snapshot))
            
            return pd.DataFrame(snapshots_data)
            
        except Exception as e:
            logger.error(f"Error creating performance snapshots DataFrame: {e}")
            return pd.DataFrame()
    
    def export_performance_report(self, filepath: str):
        """Export comprehensive performance report"""
        try:
            metrics = self.get_performance_metrics()
            trade_history_df = self.get_trade_history_df()
            snapshots_df = self.get_performance_snapshots_df()
            
            report = {
                'report_timestamp': datetime.now().isoformat(),
                'session_start': self.session_start.isoformat(),
                'performance_metrics': metrics,
                'trade_count': len(self.trade_history),
                'snapshot_count': len(self.performance_snapshots)
            }
            
            # Save main report
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            # Save detailed data
            if not trade_history_df.empty:
                trade_history_df.to_csv(filepath.replace('.json', '_trades.csv'), index=False)
            
            if not snapshots_df.empty:
                snapshots_df.to_csv(filepath.replace('.json', '_snapshots.csv'), index=False)
            
            logger.info(f"Performance report exported to {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting performance report: {e}")
    
    def get_daily_summary(self, date: datetime = None) -> Dict:
        """Get daily performance summary"""
        try:
            if date is None:
                date = datetime.now().date()
            
            # Filter trades for the specific date
            daily_trades = [
                trade for trade in self.trade_history
                if trade.timestamp.date() == date
            ]
            
            if not daily_trades:
                return {
                    'date': date.isoformat(),
                    'trades': 0,
                    'pnl': 0.0,
                    'win_rate': 0.0
                }
            
            total_pnl = sum(trade.pnl for trade in daily_trades if trade.pnl is not None)
            winning_trades = sum(1 for trade in daily_trades if trade.pnl and trade.pnl > 0)
            total_trades = len(daily_trades)
            win_rate = winning_trades / total_trades if total_trades > 0 else 0
            
            return {
                'date': date.isoformat(),
                'trades': total_trades,
                'pnl': total_pnl,
                'win_rate': win_rate,
                'winning_trades': winning_trades,
                'losing_trades': total_trades - winning_trades
            }
            
        except Exception as e:
            logger.error(f"Error getting daily summary: {e}")
            return {}
    
    def get_realtime_stats(self) -> Dict:
        """Get real-time statistics for monitoring"""
        try:
            metrics = self.get_performance_metrics()
            
            return {
                'timestamp': datetime.now().isoformat(),
                'balance': self.current_balance,
                'unrealized_pnl': self.unrealized_pnl,
                'portfolio_value': self.current_balance + self.unrealized_pnl,
                'total_return_pct': metrics['total_return'] * 100,
                'drawdown_pct': metrics['max_drawdown'] * 100,
                'win_rate_pct': metrics['win_rate'] * 100,
                'total_trades': metrics['total_trades'],
                'session_duration_hours': metrics['session_duration'] / 3600,
                'recent_pnl': metrics['recent_pnl'],
                'recent_win_rate_pct': metrics['recent_win_rate'] * 100
            }
            
        except Exception as e:
            logger.error(f"Error getting real-time stats: {e}")
            return {}


# Global performance monitor instance
performance_monitor = PerformanceMonitor()