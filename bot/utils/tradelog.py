from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any


@dataclass
class TradeLogger:
    path: str = "logs/trades.csv"

    def __post_init__(self) -> None:
        directory = os.path.dirname(self.path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        if not os.path.exists(self.path):
            with open(self.path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "symbol",
                    "action",
                    "price",
                    "size",
                    "stop",
                    "take",
                    "confidence",
                    "strategy",
                ])

    def log(self, row: Dict[str, Any]) -> None:
        with open(self.path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now(timezone.utc).isoformat(),
                row.get("symbol"),
                row.get("action"),
                row.get("price"),
                row.get("size"),
                row.get("stop"),
                row.get("take"),
                row.get("confidence"),
                row.get("strategy"),
            ])
