# System Architecture - KuCoin Futures AI Trading Bot

## Overview

This document describes the architecture and data flow of the AI trading bot.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     KuCoin Futures API                          │
│                  (Market Data & Order Execution)                │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Client Layer                           │
│              (src/api/kucoin_client.py)                         │
│  • Fetch OHLCV data      • Get account info                    │
│  • Place orders          • Manage positions                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Technical Analysis Layer                       │
│          (src/analysis/technical_indicators.py)                 │
│  • RSI • MACD • Bollinger Bands • Moving Averages              │
│  • ATR • Fibonacci • Support/Resistance                         │
└─────────────┬───────────────────────────────┬───────────────────┘
              │                               │
              ▼                               ▼
┌─────────────────────────┐      ┌──────────────────────────────┐
│   Strategy Layer        │      │    RL Agent Layer            │
│  (src/strategies/)      │      │    (src/rl/)                 │
│                         │      │                              │
│  • Scalping             │      │  • DQN Network               │
│  • Breakout             │      │  • Experience Replay         │
│  • Momentum Reversal    │      │  • Q-Learning                │
│  • Fibonacci            │      │  • Training Loop             │
└─────────────┬───────────┘      └──────────────┬───────────────┘
              │                                  │
              └──────────────┬───────────────────┘
                             ▼
                  ┌──────────────────────┐
                  │   Signal Combiner    │
                  │   (in bot.py)        │
                  │  Strategy + RL       │
                  └──────────┬───────────┘
                             │
                             ▼
              ┌──────────────────────────────┐
              │      Risk Manager            │
              │  (src/risk/risk_manager.py)  │
              │                              │
              │  • Position Sizing           │
              │  • Stop Loss Calculation     │
              │  • Risk Validation           │
              │  • Daily Loss Limits         │
              └──────────────┬───────────────┘
                             │
                             ▼
              ┌──────────────────────────────┐
              │    Execution Engine          │
              │  (src/execution/             │
              │   execution_engine.py)       │
              │                              │
              │  • Execute Signals           │
              │  • Manage Positions          │
              │  • Track Performance         │
              │  • Update Trailing Stops     │
              └──────────────┬───────────────┘
                             │
                             ▼
              ┌──────────────────────────────┐
              │    Place Orders via API      │
              │    Monitor & Close Positions │
              └──────────────────────────────┘
```

## Data Flow

### 1. Market Data Collection
```
KuCoin API → API Client → Technical Indicators → Processed Data
```

### 2. Signal Generation
```
Processed Data → Strategies → Individual Signals
                            ↓
                    Best Signal Selection
```

### 3. RL Enhancement
```
Market Data → State Vector → DQN Agent → Action (Buy/Sell/Hold)
                                       ↓
                            Strategy Signal + RL Action
                                       ↓
                              Combined Decision
```

### 4. Risk Assessment
```
Combined Signal → Risk Manager → Validated Trade
                               ↓
                    • Position Size Calculated
                    • Stop Loss Set
                    • Take Profit Set
```

### 5. Trade Execution
```
Validated Trade → Execution Engine → API Client → KuCoin API
                                    ↓
                          Position Tracked
                                    ↓
                   Monitor Price & Update Stops
```

### 6. Learning Loop
```
Trade Executed → Outcome → Reward Calculation → RL Agent
                                               ↓
                                        Update Neural Network
                                               ↓
                                        Improved Future Decisions
```

## Component Interactions

### Bot Initialization
1. Load Configuration (`config_loader.py`)
2. Initialize Logger (`logger.py`)
3. Create API Client (`kucoin_client.py`)
4. Initialize Risk Manager (`risk_manager.py`)
5. Initialize Execution Engine (`execution_engine.py`)
6. Create Strategy Instances (all strategy files)
7. Initialize DQN Agent (`dqn_agent.py`)
8. Load Previous Model (if exists)

### Trading Loop (Every 60 seconds)
```python
while running:
    # 1. Fetch Data
    market_data = api_client.get_klines()
    
    # 2. Add Indicators
    market_data = TechnicalIndicators.add_all_indicators(market_data)
    
    # 3. Get Strategy Signals
    signals = [strategy.analyze(market_data) for strategy in strategies]
    best_signal = select_best(signals)
    
    # 4. Get RL Action
    state = create_state(market_data, positions)
    rl_action = rl_agent.get_action(state)
    
    # 5. Combine Signals
    final_signal = combine(best_signal, rl_action)
    
    # 6. Risk Check
    if risk_manager.validate(final_signal):
        # 7. Execute
        position = execution_engine.execute(final_signal)
    
    # 8. Update Positions
    execution_engine.update_positions(current_price)
    
    # 9. Train RL
    reward = calculate_reward()
    rl_agent.remember(state, action, reward, next_state)
    rl_agent.train()
    
    # 10. Sleep
    time.sleep(60)
```

## Strategy Selection Logic

```
┌─────────────────────────────────────────────────────┐
│              All Strategies Analyze Market           │
└───────────────────────┬─────────────────────────────┘
                        │
        ┌───────────────┼───────────────┬───────────┐
        │               │               │           │
        ▼               ▼               ▼           ▼
  ┌─────────┐    ┌─────────┐    ┌─────────┐  ┌─────────┐
  │Scalping │    │Breakout │    │Momentum │  │  Fib    │
  │Signal   │    │Signal   │    │Reversal │  │Signal   │
  │Conf:0.7 │    │Conf:0.8 │    │Conf:0.6 │  │Conf:0.75│
  └─────────┘    └─────────┘    └─────────┘  └─────────┘
        │               │               │           │
        └───────────────┼───────────────┼───────────┘
                        ▼
                ┌───────────────┐
                │ Select Highest│
                │  Confidence   │
                └───────┬───────┘
                        ▼
                ┌───────────────┐
                │ Breakout 0.8  │  ← Selected
                └───────┬───────┘
                        │
                        ▼
                ┌───────────────┐
                │  RL Agent     │
                │  Evaluation   │
                └───────┬───────┘
                        │
                   ┌────┴────┐
                   ▼         ▼
              ┌────────┐  ┌────────┐
              │ Agrees │  │Disagrees│
              │Boost   │  │Reduce  │
              │to 0.96 │  │to 0.56 │
              └────────┘  └────────┘
```

## Risk Management Flow

```
                    ┌─────────────────┐
                    │  Trade Signal   │
                    └────────┬────────┘
                             │
                             ▼
              ┌──────────────────────────┐
              │ Calculate Position Size  │
              │ Based on:                │
              │ • Account Balance        │
              │ • Stop Loss Distance     │
              │ • Risk % (2%)            │
              └─────────────┬────────────┘
                            │
                            ▼
              ┌──────────────────────────┐
              │  Validate Trade          │
              │  Checks:                 │
              │  • Daily loss limit      │
              │  • Max positions         │
              │  • Leverage limit        │
              │  • Risk/reward ratio     │
              └─────────────┬────────────┘
                            │
                       ┌────┴────┐
                       ▼         ▼
                  ┌────────┐  ┌────────┐
                  │ PASS   │  │ REJECT │
                  └───┬────┘  └────────┘
                      │
                      ▼
          ┌───────────────────────┐
          │   Execute Trade       │
          │   With:               │
          │   • Entry Price       │
          │   • Stop Loss         │
          │   • Take Profit       │
          │   • Position Size     │
          │   • Leverage          │
          └───────────┬───────────┘
                      │
                      ▼
          ┌───────────────────────┐
          │  Monitor Position     │
          │  • Update trailing    │
          │  • Check stops        │
          │  • Calculate PnL      │
          └───────────────────────┘
```

## RL Learning Process

```
┌────────────────────────────────────────────────────┐
│                Trading Action                      │
└──────────────────────┬─────────────────────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Observe Outcome             │
        │  • Price change              │
        │  • Position closed?          │
        │  • Profit/Loss               │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Calculate Reward            │
        │  • Positive for profit       │
        │  • Negative for loss         │
        │  • Bonus for good trades     │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Store in Replay Buffer      │
        │  (State, Action, Reward,     │
        │   Next State, Done)          │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Sample Random Batch         │
        │  from Buffer                 │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Train Neural Network        │
        │  • Predict Q-values          │
        │  • Calculate loss            │
        │  • Backpropagate             │
        │  • Update weights            │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────┐
        │  Improved Decision Making    │
        │  for Future Trades           │
        └──────────────────────────────┘
```

## State Representation for RL

The bot converts market data into a state vector:

```
State Vector (15 dimensions):
┌──────────────────────────────────┐
│  0: Open/Close ratio             │
│  1: High/Close ratio             │
│  2: Low/Close ratio              │
│  3: RSI (normalized)             │
│  4: MACD                         │
│  5: MACD Signal                  │
│  6: MACD Histogram               │
│  7: Bollinger Band Position      │
│  8: EMA 9 ratio                  │
│  9: EMA 21 ratio                 │
│ 10: SMA 50 ratio                 │
│ 11: Volume (log normalized)      │
│ 12: Position open? (1/0)         │
│ 13: Position side (1/-1/0)       │
│ 14: Unrealized PnL (normalized)  │
└──────────────────────────────────┘
        │
        ▼
   Neural Network
        │
        ▼
┌──────────────────────────────────┐
│  Q-Values for Each Action:       │
│  • Hold: 0.45                    │
│  • Buy:  0.82  ← Highest         │
│  • Sell: 0.33                    │
└──────────────────────────────────┘
```

## Error Handling & Safety

```
                    ┌─────────────┐
                    │   Try       │
                    │   Execute   │
                    └──────┬──────┘
                           │
                    ┌──────┴──────┐
                    ▼             ▼
            ┌──────────┐    ┌──────────┐
            │ Success  │    │  Error   │
            └────┬─────┘    └─────┬────┘
                 │                │
                 │                ▼
                 │       ┌──────────────┐
                 │       │ Log Error    │
                 │       └──────┬───────┘
                 │              │
                 │              ▼
                 │       ┌──────────────┐
                 │       │ Don't Execute│
                 │       │ Continue Loop│
                 │       └──────────────┘
                 │
                 ▼
          ┌──────────────┐
          │ Execute Trade│
          └──────┬───────┘
                 │
                 ▼
          ┌──────────────┐
          │ Monitor      │
          │ Position     │
          └──────────────┘
```

## Shutdown Sequence

```
Ctrl+C or Exception
        │
        ▼
┌───────────────┐
│ Stop Signal   │
└───────┬───────┘
        │
        ▼
┌───────────────────┐
│ Close All         │
│ Open Positions    │
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ Save RL Model     │
│ to disk           │
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ Print Final       │
│ Statistics        │
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ Clean Shutdown    │
└───────────────────┘
```

## Performance Monitoring

The bot tracks:

```
┌─────────────────────────────────────┐
│        Performance Metrics          │
├─────────────────────────────────────┤
│ Total Trades: 234                   │
│ Winning Trades: 152 (64.96%)        │
│ Losing Trades: 82 (35.04%)          │
│ Total PnL: $1,245.67                │
│ Average PnL per Trade: $5.32        │
│ Best Trade: $125.50                 │
│ Worst Trade: -$45.20                │
│ Open Positions: 2                   │
│ Daily PnL: $87.45                   │
│ Daily Trades: 12                    │
└─────────────────────────────────────┘
```

## File Organization

```
workspace/
├── config/              # Configuration files
├── src/                 # Source code
│   ├── api/            # API integration
│   ├── analysis/       # Technical analysis
│   ├── strategies/     # Trading strategies
│   ├── rl/             # Reinforcement learning
│   ├── risk/           # Risk management
│   ├── execution/      # Trade execution
│   └── utils/          # Utilities
├── models/             # Saved ML models
├── logs/               # Log files
└── docs/               # Documentation
```

---

This architecture ensures:
- **Modularity**: Each component is independent
- **Scalability**: Easy to add new strategies or indicators
- **Maintainability**: Clear separation of concerns
- **Testability**: Each component can be tested independently
- **Reliability**: Multiple safety checks and error handling
- **Performance**: Efficient data flow and processing
