"""
Main entry point: orchestrates broker, agent, engine, and UI
"""
import sys
import threading
import time

from app import config, data
from app.broker import get_broker
from app.rl import DQNAgent
from app.engine import TradingEngine, run_trading_loop
from app.ui import create_dashboard


def main():
    """Main entry point"""
    print("=" * 60)
    print("🤖 MVP KuCoin Futures Trading Bot")
    print("=" * 60)
    print()
    
    # Initialize components
    print("📦 Initializing components...")
    
    # Broker
    broker = get_broker()
    
    # RL Agent
    agent = DQNAgent(
        state_size=6,
        action_size=3,
        hidden_size=32,
        learning_rate=0.001,
        gamma=0.95,
        epsilon_start=1.0,
        epsilon_min=0.1,
        epsilon_decay=0.995,
        batch_size=32,
        buffer_size=5000,
        target_update_freq=200
    )
    
    # Trading Engine
    engine = TradingEngine(broker, agent)
    
    # Fetch top symbols
    print(f"\n🔍 Fetching top {config.TOP_N} symbols...")
    symbols = data.get_top_symbols()
    
    if not symbols or len(symbols) == 0:
        print("❌ No symbols found. Exiting.")
        sys.exit(1)
    
    print(f"✅ Trading symbols: {', '.join(symbols)}")
    
    # Prime data for all symbols
    print(f"\n📊 Loading initial data for {len(symbols)} symbols...")
    for i, symbol in enumerate(symbols):
        print(f"  [{i+1}/{len(symbols)}] Fetching {symbol}...")
        bars = data.fetch_ohlcv(symbol, config.MAX_BARS)
        if len(bars) < 10:
            print(f"    ⚠️  Warning: Only {len(bars)} bars loaded")
        time.sleep(0.3)  # Rate limiting
    
    print("✅ Initial data loaded")
    
    # Running flag for trading loop control
    running_flag = {"value": False}
    
    # Create dashboard
    print(f"\n🌐 Setting up dashboard on port {config.DASHBOARD_PORT}...")
    app = create_dashboard(broker, symbols, running_flag)
    
    # Start trading loop in background thread
    trading_thread = threading.Thread(
        target=run_trading_loop,
        args=(engine, symbols, running_flag),
        daemon=True
    )
    trading_thread.start()
    
    # Launch dashboard
    print("\n" + "=" * 60)
    print(f"✅ Dashboard ready at: http://localhost:{config.DASHBOARD_PORT}")
    print("=" * 60)
    print("\n📌 Instructions:")
    print("  1. Open the dashboard in your browser")
    print("  2. Click 'Start' to begin trading")
    print("  3. Monitor positions and trades")
    print("  4. Click 'Stop' to pause trading")
    print("  5. Press Ctrl+C to exit")
    print()
    print("⚠️  DISCLAIMER: Trading carries risk. This is experimental software.")
    print("    Use at your own risk. Test in paper mode first!")
    print("=" * 60)
    print()
    
    try:
        app.run_server(
            host="0.0.0.0",
            port=config.DASHBOARD_PORT,
            debug=False
        )
    except KeyboardInterrupt:
        print("\n\n⚠️  Shutting down...")
        running_flag["value"] = False
        time.sleep(2)
        print("👋 Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
