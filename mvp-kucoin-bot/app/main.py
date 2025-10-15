"""
Main entry point for the KuCoin Futures Trading Bot
"""
import threading
import time
import signal
import sys
from . import config
from .data import data_manager
from .broker import get_broker
from .rl import DQNAgent
from .engine import engine
from .ui import create_dashboard

# Global variables
broker = None
agent = None
trading_thread = None
shutdown_event = threading.Event()

def initialize_components():
    """Initialize all bot components"""
    global broker, agent
    
    print("Initializing KuCoin Futures Trading Bot...")
    
    # Validate configuration
    config.validate_config()
    
    # Initialize broker
    broker = get_broker()
    
    # Initialize RL agent
    agent = DQNAgent(state_size=5, action_size=3)
    agent.load()  # Try to load existing model
    
    # Set global references for other modules
    import app.broker
    import app.rl
    app.broker.broker = broker
    app.rl.agent = agent
    
    print("Components initialized successfully")

def get_trading_symbols():
    """Get and prime trading symbols"""
    print("Fetching trading symbols...")
    symbols = data_manager.get_top_symbols(config.TOP_N)
    
    if not symbols:
        print("Error: No trading symbols found")
        return []
    
    # Prime data for all symbols
    data_manager.prime_all_symbols(symbols)
    
    # Set symbols in engine
    engine.set_symbols(symbols)
    
    return symbols

def trading_loop():
    """Main trading loop that runs in a separate thread"""
    print("Starting trading loop...")
    
    while not shutdown_event.is_set():
        try:
            if engine.running:
                # Process each symbol
                for symbol in engine.symbols:
                    if shutdown_event.is_set():
                        break
                    
                    try:
                        result = engine.process_symbol(symbol)
                        
                        # Log significant actions
                        action = result.get('action')
                        if action in ['position_opened', 'position_closed']:
                            print(f"Action: {action} for {symbol}")
                        elif action == 'error':
                            print(f"Error processing {symbol}: {result.get('reason')}")
                    
                    except Exception as e:
                        print(f"Error processing symbol {symbol}: {e}")
                    
                    # Small delay between symbols
                    time.sleep(0.5)
                
                # Longer delay between full cycles
                time.sleep(30)
            else:
                # Engine not running, just wait
                time.sleep(5)
                
        except Exception as e:
            print(f"Error in trading loop: {e}")
            time.sleep(10)  # Wait before retrying
    
    print("Trading loop stopped")

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    print("\nReceived shutdown signal. Stopping bot...")
    shutdown_bot()

def shutdown_bot():
    """Gracefully shutdown the bot"""
    global trading_thread
    
    print("Shutting down trading bot...")
    
    # Stop the engine
    engine.stop()
    
    # Signal trading thread to stop
    shutdown_event.set()
    
    # Wait for trading thread to finish
    if trading_thread and trading_thread.is_alive():
        print("Waiting for trading thread to finish...")
        trading_thread.join(timeout=10)
    
    # Save RL agent model
    if agent:
        agent.save()
    
    print("Bot shutdown complete")

def main():
    """Main function"""
    try:
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Initialize components
        initialize_components()
        
        # Get trading symbols
        symbols = get_trading_symbols()
        if not symbols:
            print("Error: Could not fetch trading symbols")
            return
        
        print(f"Bot initialized with {len(symbols)} symbols: {symbols}")
        
        # Start trading thread
        global trading_thread
        trading_thread = threading.Thread(target=trading_loop, daemon=True)
        trading_thread.start()
        
        # Create and run dashboard
        print(f"Starting dashboard on http://localhost:{config.DASHBOARD_PORT}")
        app = create_dashboard()
        
        # Run the dashboard
        app.run_server(
            host='0.0.0.0',
            port=config.DASHBOARD_PORT,
            debug=False,
            use_reloader=False  # Important: disable reloader in production
        )
        
    except KeyboardInterrupt:
        print("\nKeyboard interrupt received")
        shutdown_bot()
    except Exception as e:
        print(f"Fatal error: {e}")
        shutdown_bot()
        sys.exit(1)

if __name__ == "__main__":
    main()