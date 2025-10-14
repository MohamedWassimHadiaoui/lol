#!/usr/bin/env python3
"""
AI Trading Bot Runner

This script provides an easy way to run the AI trading bot with different modes.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from src.main import main

if __name__ == "__main__":
    asyncio.run(main())