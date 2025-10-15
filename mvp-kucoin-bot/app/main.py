"""Main application entry point for the KuCoin Futures AI Trading Bot."""

import time
import threading
import logging
import signal
import sys
from typing import Optional

try:
    from .config import Config
    from .data import DataManager
    from .strategies import StrategyManager
    from .risk import RiskManager
    from .broker import get_broker
    from .rl import DQNAgent
    from .engine import TradingEngine
    from .ui import TradingDashboard
except ImportError:
    from config import Config
    from data import DataManager
    from strategies import StrategyManager
    from risk import RiskManager
    from broker import get_broker
    from rl import DQNAgent
    from engine import TradingEngine
    from ui import TradingDashboard

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('trading_bot.log')
    ]
)

logger = logging.getLogger(__name__)

class TradingBotApp:
    """Main application class for the trading bot."""
    
    def __init__(self):
        self.config = None
        self.data_manager = None
        self.strategies = None
        self.risk_manager = None
        self.broker = None
        self.agent = None
        self.engine = None
        self.dashboard = None
        self.trading_thread = None
        self.running = False
        
    def initialize(self):
        """Initialize all components."""
        try:
            logger.info("Initializing KuCoin Futures AI Trading Bot...")
            
            # Load and validate configuration
            self.config = Config()
            self.config.validate()
            logger.info(f"Configuration loaded: {self.config.get_summary()}")
            
            # Initialize components
            self.data_manager = DataManager(self.config)
            self.strategies = StrategyManager()
            self.risk_manager = RiskManager(self.config)
            self.broker = get_broker(self.config)
            self.agent = DQNAgent(self.config)
            self.engine = TradingEngine(
                self.config, self.data_manager, self.strategies, 
                self.risk_manager, self.broker, self.agent
            )
            
            # Get top symbols
            symbols = self.data_manager.get_top_symbols(self.config.TOP_N)
            logger.info(f"Selected symbols: {symbols}")
            
            # Initialize engine with symbols
            self.engine.initialize(symbols)
            
            # Load saved model if exists
            self.engine.load_agent_model()
            
            # Initialize dashboard
            self.dashboard = TradingDashboard(
                self.config, self.data_manager, self.strategies, 
                self.broker, self.engine
            )
            
            logger.info("All components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing application: {e}")
            return False
    
    def start_trading_loop(self):
        """Start the trading loop in a separate thread."""
        def trading_loop():
            logger.info("Trading loop started")
            while self.running:
                try:
                    if self.engine.is_running():
                        self.engine.tick()
                    time.sleep(0.5)  # 500ms between ticks
                except Exception as e:
                    logger.error(f"Error in trading loop: {e}")
                    time.sleep(1)  # Wait before retrying
            logger.info("Trading loop stopped")
        
        self.trading_thread = threading.Thread(target=trading_loop, daemon=True)
        self.trading_thread.start()
    
    def start(self):
        """Start the application."""
        if not self.initialize():
            logger.error("Failed to initialize application")
            return False
        
        try:
            self.running = True
            
            # Start trading loop
            self.start_trading_loop()
            
            # Start dashboard
            logger.info("Starting web dashboard...")
            logger.info(f"Dashboard available at: http://localhost:{self.config.DASHBOARD_PORT}")
            logger.info("Press Ctrl+C to stop the application")
            
            self.dashboard.run(debug=False)
            
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
            self.stop()
        except Exception as e:
            logger.error(f"Error running application: {e}")
            self.stop()
    
    def stop(self):
        """Stop the application gracefully."""
        logger.info("Stopping application...")
        
        try:
            # Stop trading engine
            if self.engine:
                self.engine.stop()
                
                # Save agent model
                self.engine.save_agent_model()
                logger.info("Agent model saved")
            
            # Stop trading loop
            self.running = False
            
            # Wait for trading thread to finish
            if self.trading_thread and self.trading_thread.is_alive():
                self.trading_thread.join(timeout=5)
            
            # Log final performance
            if self.engine:
                stats = self.engine.get_performance_stats()
                logger.info(f"Final performance: {stats}")
            
            logger.info("Application stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping application: {e}")
    
    def signal_handler(self, signum, frame):
        """Handle interrupt signals."""
        logger.info(f"Received signal {signum}")
        self.stop()
        sys.exit(0)

def main():
    """Main entry point."""
    app = TradingBotApp()
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, app.signal_handler)
    signal.signal(signal.SIGTERM, app.signal_handler)
    
    try:
        app.start()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()