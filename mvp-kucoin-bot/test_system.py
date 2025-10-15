#!/usr/bin/env python3
"""Test script to verify the trading bot system works correctly."""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.config import Config
from app.data import DataManager
from app.strategies import StrategyManager
from app.risk import RiskManager
from app.broker import get_broker
from app.rl import DQNAgent
from app.engine import TradingEngine

def test_system():
    """Test all system components."""
    print("🧪 Testing KuCoin Futures AI Trading Bot System...")
    
    try:
        # Test 1: Configuration
        print("\n1. Testing Configuration...")
        config = Config()
        config.validate()
        print(f"   ✅ Config loaded: {config.get_summary()}")
        
        # Test 2: Data Manager
        print("\n2. Testing Data Manager...")
        data_manager = DataManager(config)
        symbols = data_manager.get_top_symbols(5)  # Test with 5 symbols
        print(f"   ✅ Got {len(symbols)} symbols: {symbols[:3]}...")
        
        # Test 3: Data Fetching
        print("\n3. Testing Data Fetching...")
        test_symbol = symbols[0]
        bars = data_manager.fetch_ohlcv(test_symbol)
        print(f"   ✅ Fetched {len(bars)} bars for {test_symbol}")
        
        # Test 4: Strategies
        print("\n4. Testing Strategies...")
        strategies = StrategyManager()
        signals = strategies.get_signals(test_symbol, bars)
        print(f"   ✅ Strategy signals: {signals}")
        
        # Test 5: Risk Management
        print("\n5. Testing Risk Management...")
        risk_manager = RiskManager(config)
        equity = 10000.0
        entry_price = bars[-1][4]  # Latest close
        stop_price = entry_price * 0.98  # 2% stop loss
        size = risk_manager.calculate_position_size(equity, entry_price, stop_price, "BUY")
        print(f"   ✅ Position size calculation: {size} contracts")
        
        # Test 6: Broker
        print("\n6. Testing Broker...")
        broker = get_broker(config)
        print(f"   ✅ Broker initialized: {type(broker).__name__}")
        
        # Test 7: RL Agent
        print("\n7. Testing RL Agent...")
        agent = DQNAgent(config)
        state = agent.get_state_vector(test_symbol, data_manager, strategies, broker)
        action = agent.act(state)
        print(f"   ✅ Agent state: {state}, action: {action}")
        
        # Test 8: Trading Engine
        print("\n8. Testing Trading Engine...")
        engine = TradingEngine(config, data_manager, strategies, risk_manager, broker, agent)
        engine.initialize(symbols[:3])  # Test with 3 symbols
        print(f"   ✅ Engine initialized with {len(engine.symbols)} symbols")
        
        # Test 9: One Trading Tick
        print("\n9. Testing Trading Tick...")
        engine.start()
        engine.tick()  # Process one tick
        stats = engine.get_performance_stats()
        print(f"   ✅ Trading tick completed. Stats: {stats}")
        engine.stop()
        
        print("\n🎉 All tests passed! The system is working correctly.")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_system()
    sys.exit(0 if success else 1)