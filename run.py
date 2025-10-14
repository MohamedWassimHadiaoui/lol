#!/usr/bin/env python3
"""
Convenience script to run the KuCoin Futures AI Trading Bot
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.bot import main

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║        KuCoin Futures AI Trading Bot                        ║
    ║        Self-Learning Reinforcement Learning Bot             ║
    ║                                                              ║
    ║        ⚠️  WARNING: Use at your own risk!                    ║
    ║        📊 Start in sandbox mode first!                       ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Run the bot
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Bot stopped by user. Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        sys.exit(1)
