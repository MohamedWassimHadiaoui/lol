from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import pandas as pd

from .base import Signal, Strategy
from .scalping import ScalpingStrategy
from .breakout import BreakoutStrategy
from .momentum_reversal import MomentumReversalStrategy
from .fibonacci import FibonacciRetracementStrategy


@dataclass
class StrategySelector:
    strategies: Dict[str, Strategy]

    def select(self, df: pd.DataFrame) -> str:
        # Simple heuristic: use volatility and trend
        recent = df.tail(50)
        volatility = recent["close"].pct_change().std()
        trend = recent["close"].iloc[-1] - recent["close"].iloc[0]
        if volatility < 0.002:
            return "scalping"
        if trend > 0:
            return "breakout"
        if trend < 0:
            return "momentum_reversal"
        return "fibonacci"

    def run(self, df: pd.DataFrame) -> Signal:
        key = self.select(df)
        return self.strategies[key].generate(df)


def default_selector() -> StrategySelector:
    return StrategySelector(
        strategies={
            "scalping": ScalpingStrategy(),
            "breakout": BreakoutStrategy(),
            "momentum_reversal": MomentumReversalStrategy(),
            "fibonacci": FibonacciRetracementStrategy(),
        }
    )
