"""
Logging configuration and utilities
"""
import sys
import os
from datetime import datetime
from loguru import logger
from pathlib import Path

from ..config.settings import settings


def setup_logging():
    """Setup logging configuration"""
    try:
        # Remove default logger
        logger.remove()
        
        # Create logs directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Console logging
        logger.add(
            sys.stdout,
            level=settings.logging.log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                   "<level>{level: <8}</level> | "
                   "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                   "<level>{message}</level>",
            colorize=True
        )
        
        # File logging - main log
        logger.add(
            settings.logging.log_file,
            level=settings.logging.log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            rotation="100 MB",
            retention="30 days",
            compression="zip"
        )
        
        # File logging - trading specific
        logger.add(
            "logs/trading.log",
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
            filter=lambda record: "trade" in record["message"].lower() or "position" in record["message"].lower(),
            rotation="50 MB",
            retention="90 days"
        )
        
        # File logging - errors only
        logger.add(
            "logs/errors.log",
            level="ERROR",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            rotation="10 MB",
            retention="90 days"
        )
        
        # Performance logging
        logger.add(
            "logs/performance.log",
            level="INFO",
            format="{time:YYYY-MM-DD HH:mm:ss} | {message}",
            filter=lambda record: "performance" in record["message"].lower() or "metrics" in record["message"].lower(),
            rotation="20 MB",
            retention="60 days"
        )
        
        logger.info("Logging system initialized")
        
    except Exception as e:
        print(f"Error setting up logging: {e}")


def log_trade_execution(trade_info: dict):
    """Log trade execution details"""
    try:
        logger.info(f"TRADE_EXECUTION: {trade_info}")
    except Exception as e:
        logger.error(f"Error logging trade execution: {e}")


def log_performance_metrics(metrics: dict):
    """Log performance metrics"""
    try:
        logger.info(f"PERFORMANCE_METRICS: {metrics}")
    except Exception as e:
        logger.error(f"Error logging performance metrics: {e}")


def log_risk_alert(alert_info: dict):
    """Log risk management alerts"""
    try:
        logger.warning(f"RISK_ALERT: {alert_info}")
    except Exception as e:
        logger.error(f"Error logging risk alert: {e}")


def log_strategy_signal(signal_info: dict):
    """Log strategy signals"""
    try:
        logger.info(f"STRATEGY_SIGNAL: {signal_info}")
    except Exception as e:
        logger.error(f"Error logging strategy signal: {e}")


class TradingLogger:
    """Specialized logger for trading operations"""
    
    def __init__(self, name: str = "TradingBot"):
        self.name = name
        self.session_start = datetime.now()
    
    def log_session_start(self, config: dict):
        """Log trading session start"""
        logger.info(f"=== TRADING SESSION START ===")
        logger.info(f"Session ID: {self.session_start.strftime('%Y%m%d_%H%M%S')}")
        logger.info(f"Configuration: {config}")
    
    def log_session_end(self, summary: dict):
        """Log trading session end"""
        session_duration = datetime.now() - self.session_start
        logger.info(f"=== TRADING SESSION END ===")
        logger.info(f"Session Duration: {session_duration}")
        logger.info(f"Session Summary: {summary}")
    
    def log_market_data_update(self, symbol: str, price: float, volume: float):
        """Log market data updates"""
        logger.debug(f"MARKET_DATA: {symbol} Price: {price:.2f} Volume: {volume:.2f}")
    
    def log_signal_generation(self, strategy: str, signal_type: str, confidence: float):
        """Log signal generation"""
        logger.info(f"SIGNAL: Strategy={strategy} Type={signal_type} Confidence={confidence:.2f}")
    
    def log_position_update(self, position_id: str, action: str, details: dict):
        """Log position updates"""
        logger.info(f"POSITION: ID={position_id} Action={action} Details={details}")
    
    def log_risk_check(self, check_type: str, result: bool, details: dict):
        """Log risk management checks"""
        status = "PASSED" if result else "FAILED"
        logger.info(f"RISK_CHECK: Type={check_type} Status={status} Details={details}")
    
    def log_order_execution(self, order_id: str, side: str, size: float, price: float, status: str):
        """Log order execution"""
        logger.info(f"ORDER: ID={order_id} Side={side} Size={size:.4f} Price={price:.2f} Status={status}")
    
    def log_pnl_update(self, position_id: str, realized_pnl: float, unrealized_pnl: float):
        """Log PnL updates"""
        logger.info(f"PNL: Position={position_id} Realized={realized_pnl:.2f} Unrealized={unrealized_pnl:.2f}")
    
    def log_error_with_context(self, error: Exception, context: dict):
        """Log errors with additional context"""
        logger.error(f"ERROR: {str(error)} Context: {context}")
    
    def log_performance_snapshot(self, metrics: dict):
        """Log performance snapshot"""
        logger.info(f"PERFORMANCE_SNAPSHOT: {metrics}")


# Global trading logger instance
trading_logger = TradingLogger()