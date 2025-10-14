"""
Logging Utility
Provides colored logging with file and console output
"""

import os
import logging
import colorlog
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional


class TradingLogger:
    """Custom logger for the trading bot"""
    
    def __init__(
        self,
        name: str = "TradingBot",
        log_level: str = "INFO",
        log_file: Optional[str] = None,
        max_file_size: int = 10485760,  # 10 MB
        backup_count: int = 5
    ):
        """
        Initialize the logger
        
        Args:
            name: Logger name
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
            log_file: Path to log file
            max_file_size: Maximum log file size in bytes
            backup_count: Number of backup files to keep
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Create formatters
        console_formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            }
        )
        
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (if log file specified)
        if log_file:
            # Create log directory if it doesn't exist
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=max_file_size,
                backupCount=backup_count
            )
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
    
    def debug(self, message: str) -> None:
        """Log debug message"""
        self.logger.debug(message)
    
    def info(self, message: str) -> None:
        """Log info message"""
        self.logger.info(message)
    
    def warning(self, message: str) -> None:
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message: str) -> None:
        """Log error message"""
        self.logger.error(message)
    
    def critical(self, message: str) -> None:
        """Log critical message"""
        self.logger.critical(message)
    
    def trade(self, message: str) -> None:
        """Log trade-related message with special formatting"""
        self.logger.info(f"[TRADE] {message}")
    
    def strategy(self, message: str) -> None:
        """Log strategy-related message"""
        self.logger.info(f"[STRATEGY] {message}")
    
    def rl(self, message: str) -> None:
        """Log reinforcement learning message"""
        self.logger.info(f"[RL] {message}")


# Global logger instance
_logger_instance = None


def get_logger(
    name: str = "TradingBot",
    log_level: str = "INFO",
    log_file: Optional[str] = "logs/trading_bot.log"
) -> TradingLogger:
    """
    Get global logger instance
    
    Args:
        name: Logger name
        log_level: Logging level
        log_file: Path to log file
        
    Returns:
        TradingLogger instance
    """
    global _logger_instance
    
    if _logger_instance is None:
        _logger_instance = TradingLogger(name, log_level, log_file)
    
    return _logger_instance
