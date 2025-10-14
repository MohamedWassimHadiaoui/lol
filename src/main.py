"""
Main AI Trading Bot Orchestrator

This is the main entry point for the AI-powered trading bot that integrates
all components including strategies, ML models, risk management, and execution.
"""
import asyncio
import signal
import sys
from datetime import datetime
from typing import Dict, Optional
from loguru import logger

from .config.settings import settings
from .utils.logger import setup_logging, trading_logger
from .utils.monitoring import performance_monitor, TradeMetrics
from .execution.trade_executor import TradeExecutor
from .ml.rl_trainer import RLTrainer


class AITradingBot:
    """
    Main AI Trading Bot class that orchestrates all components
    
    This class manages the entire trading system including:
    - Real-time market data processing
    - Strategy signal generation
    - ML-based decision making
    - Risk management
    - Trade execution
    - Performance monitoring
    """
    
    def __init__(self):
        self.trade_executor = None
        self.rl_trainer = None
        self.is_running = False
        self.shutdown_event = asyncio.Event()
        
        # Initialize logging
        setup_logging()
        
        # Initialize performance monitoring
        performance_monitor.set_initial_balance(settings.trading.initial_balance)
        
        logger.info("AI Trading Bot initialized")
    
    async def initialize(self) -> bool:
        """Initialize all bot components"""
        try:
            logger.info("Initializing AI Trading Bot components...")
            
            # Initialize trade executor
            self.trade_executor = TradeExecutor(settings.trading.initial_balance)
            
            if not await self.trade_executor.initialize():
                logger.error("Failed to initialize Trade Executor")
                return False
            
            # Initialize RL trainer (for training mode)
            self.rl_trainer = RLTrainer(use_double_dqn=True)
            
            # Log session start
            config = {
                'symbol': settings.trading.symbol,
                'initial_balance': settings.trading.initial_balance,
                'risk_per_trade': settings.trading.risk_per_trade,
                'max_position_size': settings.trading.max_position_size,
                'stop_loss_percentage': settings.trading.stop_loss_percentage,
                'take_profit_percentage': settings.trading.take_profit_percentage
            }
            
            trading_logger.log_session_start(config)
            
            logger.info("AI Trading Bot initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing AI Trading Bot: {e}")
            return False
    
    async def start_live_trading(self):
        """Start live trading mode"""
        try:
            if not await self.initialize():
                logger.error("Failed to initialize bot")
                return
            
            logger.info("Starting live trading mode...")
            self.is_running = True
            
            # Setup signal handlers for graceful shutdown
            self._setup_signal_handlers()
            
            # Start performance monitoring task
            monitoring_task = asyncio.create_task(self._performance_monitoring_loop())
            
            # Start trade execution
            execution_task = asyncio.create_task(self.trade_executor.start_trading())
            
            # Wait for shutdown signal
            await self.shutdown_event.wait()
            
            # Cancel tasks
            monitoring_task.cancel()
            execution_task.cancel()
            
            # Wait for tasks to complete
            await asyncio.gather(monitoring_task, execution_task, return_exceptions=True)
            
            # Generate final report
            await self._generate_final_report()
            
            logger.info("Live trading stopped")
            
        except Exception as e:
            logger.error(f"Error in live trading: {e}")
        finally:
            await self.shutdown()
    
    async def start_training_mode(self, data_file: str = None, episodes: int = None):
        """Start ML model training mode"""
        try:
            if not await self.initialize():
                logger.error("Failed to initialize bot")
                return
            
            logger.info("Starting training mode...")
            
            # Load training data
            if data_file:
                import pandas as pd
                training_data = pd.read_csv(data_file)
                logger.info(f"Loaded training data from {data_file}: {len(training_data)} samples")
            else:
                # Fetch recent market data for training
                training_data = await self.trade_executor.kucoin_client.get_market_data(
                    timeframe='1h', limit=2000
                )
                logger.info(f"Fetched training data: {len(training_data)} samples")
            
            if training_data.empty:
                logger.error("No training data available")
                return
            
            # Set training episodes if specified
            if episodes:
                self.rl_trainer.episodes = episodes
            
            # Start training
            training_report = self.rl_trainer.train(
                data=training_data,
                initial_balance=settings.trading.initial_balance
            )
            
            # Log training results
            logger.info("Training completed successfully")
            logger.info(f"Training Report: {training_report}")
            
            # Plot training progress
            self.rl_trainer.plot_training_progress("logs/training_progress.png")
            
            # Save training history
            self.rl_trainer.save_training_history("logs/training_history.json")
            
        except Exception as e:
            logger.error(f"Error in training mode: {e}")
        finally:
            await self.shutdown()
    
    async def start_backtesting_mode(self, data_file: str, model_path: str = None):
        """Start backtesting mode"""
        try:
            if not await self.initialize():
                logger.error("Failed to initialize bot")
                return
            
            logger.info("Starting backtesting mode...")
            
            # Load backtesting data
            import pandas as pd
            backtest_data = pd.read_csv(data_file)
            logger.info(f"Loaded backtest data: {len(backtest_data)} samples")
            
            if model_path:
                # Evaluate trained ML model
                evaluation_results = self.rl_trainer.evaluate(
                    data=backtest_data,
                    model_path=model_path,
                    initial_balance=settings.trading.initial_balance,
                    episodes=10
                )
                
                logger.info("Backtesting with ML model completed")
                logger.info(f"Evaluation Results: {evaluation_results}")
            else:
                # Backtest with strategies only
                await self._strategy_backtest(backtest_data)
            
        except Exception as e:
            logger.error(f"Error in backtesting mode: {e}")
        finally:
            await self.shutdown()
    
    async def _strategy_backtest(self, data: 'pd.DataFrame'):
        """Run strategy-only backtest"""
        try:
            from .utils.technical_indicators import TechnicalIndicators
            
            # Calculate indicators for entire dataset
            indicators = TechnicalIndicators.calculate_all_indicators(data)
            
            # Initialize backtest metrics
            balance = settings.trading.initial_balance
            positions = []
            trades = []
            
            logger.info("Running strategy backtest...")
            
            # Simulate trading through historical data
            for i in range(50, len(data)):  # Start after enough data for indicators
                current_data = data.iloc[:i+1]
                current_indicators = {}
                
                # Extract current indicator values
                for key, value in indicators.items():
                    if isinstance(value, dict):
                        current_indicators[key] = {}
                        for subkey, subvalue in value.items():
                            if hasattr(subvalue, 'iloc') and len(subvalue) > i:
                                current_indicators[key][subkey] = subvalue.iloc[:i+1]
                    elif hasattr(value, 'iloc') and len(value) > i:
                        current_indicators[key] = value.iloc[:i+1]
                
                # Get strategy signal
                signal = self.trade_executor.strategy_manager.get_trading_signal(
                    current_data, current_indicators
                )
                
                # Simulate trade execution
                if signal.signal_type.value != 'hold' and len(positions) == 0:
                    current_price = data.iloc[i]['close']
                    position_size = (balance * 0.1) / current_price  # 10% of balance
                    
                    positions.append({
                        'entry_price': current_price,
                        'entry_time': data.index[i],
                        'size': position_size,
                        'type': signal.signal_type.value,
                        'stop_loss': signal.stop_loss,
                        'take_profit': signal.take_profit
                    })
                
                # Check exit conditions
                elif len(positions) > 0:
                    position = positions[0]
                    current_price = data.iloc[i]['close']
                    
                    should_exit = False
                    exit_reason = ""
                    
                    # Check stop loss
                    if position['stop_loss']:
                        if position['type'] == 'buy' and current_price <= position['stop_loss']:
                            should_exit = True
                            exit_reason = "stop_loss"
                        elif position['type'] == 'sell' and current_price >= position['stop_loss']:
                            should_exit = True
                            exit_reason = "stop_loss"
                    
                    # Check take profit
                    if not should_exit and position['take_profit']:
                        if position['type'] == 'buy' and current_price >= position['take_profit']:
                            should_exit = True
                            exit_reason = "take_profit"
                        elif position['type'] == 'sell' and current_price <= position['take_profit']:
                            should_exit = True
                            exit_reason = "take_profit"
                    
                    if should_exit:
                        # Calculate PnL
                        if position['type'] == 'buy':
                            pnl = position['size'] * (current_price - position['entry_price'])
                        else:
                            pnl = position['size'] * (position['entry_price'] - current_price)
                        
                        balance += pnl
                        
                        trades.append({
                            'entry_time': position['entry_time'],
                            'exit_time': data.index[i],
                            'entry_price': position['entry_price'],
                            'exit_price': current_price,
                            'size': position['size'],
                            'pnl': pnl,
                            'type': position['type'],
                            'exit_reason': exit_reason
                        })
                        
                        positions.clear()
            
            # Calculate backtest results
            if trades:
                total_trades = len(trades)
                winning_trades = len([t for t in trades if t['pnl'] > 0])
                total_pnl = sum(t['pnl'] for t in trades)
                win_rate = winning_trades / total_trades
                
                backtest_results = {
                    'initial_balance': settings.trading.initial_balance,
                    'final_balance': balance,
                    'total_return': (balance - settings.trading.initial_balance) / settings.trading.initial_balance,
                    'total_trades': total_trades,
                    'winning_trades': winning_trades,
                    'win_rate': win_rate,
                    'total_pnl': total_pnl,
                    'avg_trade': total_pnl / total_trades if total_trades > 0 else 0
                }
                
                logger.info("Strategy backtest completed")
                logger.info(f"Backtest Results: {backtest_results}")
            else:
                logger.warning("No trades executed during backtest")
            
        except Exception as e:
            logger.error(f"Error in strategy backtest: {e}")
    
    async def _performance_monitoring_loop(self):
        """Performance monitoring loop"""
        try:
            while self.is_running:
                # Take performance snapshot
                snapshot = performance_monitor.take_performance_snapshot()
                
                if snapshot:
                    # Log performance metrics periodically
                    metrics = performance_monitor.get_realtime_stats()
                    trading_logger.log_performance_snapshot(metrics)
                
                # Wait before next snapshot
                await asyncio.sleep(300)  # 5 minutes
                
        except asyncio.CancelledError:
            logger.info("Performance monitoring stopped")
        except Exception as e:
            logger.error(f"Error in performance monitoring: {e}")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating shutdown...")
            asyncio.create_task(self._initiate_shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def _initiate_shutdown(self):
        """Initiate graceful shutdown"""
        logger.info("Initiating graceful shutdown...")
        self.is_running = False
        self.shutdown_event.set()
    
    async def _generate_final_report(self):
        """Generate final trading session report"""
        try:
            # Get final performance metrics
            final_metrics = performance_monitor.get_performance_metrics()
            
            # Get trade executor status
            executor_status = self.trade_executor.get_status() if self.trade_executor else {}
            
            # Generate session summary
            session_summary = {
                'session_duration': final_metrics.get('session_duration', 0),
                'total_trades': final_metrics.get('total_trades', 0),
                'win_rate': final_metrics.get('win_rate', 0),
                'total_return': final_metrics.get('total_return', 0),
                'final_balance': final_metrics.get('current_balance', 0),
                'max_drawdown': final_metrics.get('max_drawdown', 0),
                'sharpe_ratio': final_metrics.get('sharpe_ratio', 0)
            }
            
            # Log session end
            trading_logger.log_session_end(session_summary)
            
            # Export detailed performance report
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            report_path = f"logs/performance_report_{timestamp}.json"
            performance_monitor.export_performance_report(report_path)
            
            logger.info(f"Final report generated: {report_path}")
            
        except Exception as e:
            logger.error(f"Error generating final report: {e}")
    
    async def shutdown(self):
        """Shutdown the bot"""
        try:
            logger.info("Shutting down AI Trading Bot...")
            
            if self.trade_executor:
                await self.trade_executor.stop_trading()
            
            self.is_running = False
            
            logger.info("AI Trading Bot shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
    
    def get_status(self) -> Dict:
        """Get current bot status"""
        try:
            status = {
                'is_running': self.is_running,
                'timestamp': datetime.now().isoformat(),
                'performance_metrics': performance_monitor.get_realtime_stats(),
            }
            
            if self.trade_executor:
                status['executor_status'] = self.trade_executor.get_status()
            
            return status
            
        except Exception as e:
            logger.error(f"Error getting bot status: {e}")
            return {'error': str(e)}


async def main():
    """Main entry point"""
    try:
        # Parse command line arguments
        import argparse
        parser = argparse.ArgumentParser(description='AI Trading Bot')
        parser.add_argument('--mode', choices=['live', 'train', 'backtest'], 
                          default='live', help='Bot operation mode')
        parser.add_argument('--data', type=str, help='Data file for training/backtesting')
        parser.add_argument('--model', type=str, help='Model path for backtesting')
        parser.add_argument('--episodes', type=int, help='Training episodes')
        
        args = parser.parse_args()
        
        # Create and start bot
        bot = AITradingBot()
        
        if args.mode == 'live':
            await bot.start_live_trading()
        elif args.mode == 'train':
            await bot.start_training_mode(args.data, args.episodes)
        elif args.mode == 'backtest':
            if not args.data:
                logger.error("Data file required for backtesting")
                return
            await bot.start_backtesting_mode(args.data, args.model)
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Critical error: {e}")
    finally:
        logger.info("Bot execution completed")


if __name__ == "__main__":
    asyncio.run(main())