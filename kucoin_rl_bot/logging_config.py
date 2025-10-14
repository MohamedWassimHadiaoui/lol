import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional


def configure_logging(level: str = "INFO", log_dir: str = "logs", file_name: str = "bot.log") -> None:
    """Configure console and rotating file logging.

    Creates the log directory if it does not exist and sets a concise format
    suitable for both development and production.
    """
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, file_name)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.setLevel(numeric_level)

    file_handler: Optional[RotatingFileHandler] = RotatingFileHandler(
        log_path, maxBytes=5_000_000, backupCount=3
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(numeric_level)

    root = logging.getLogger()
    root.setLevel(numeric_level)

    # Avoid duplicate handlers if reconfigured
    for h in list(root.handlers):
        root.removeHandler(h)

    root.addHandler(console)
    root.addHandler(file_handler)
