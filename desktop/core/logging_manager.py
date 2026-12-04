"""Structured application logging for AI Agent Beacon."""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

APP_DIR_NAME = "AI Agent Beacon"
LOG_FILE_NAME = "beacon.log"


def get_log_dir(base_dir: Optional[Path] = None) -> Path:
    """Return the user-level log directory on Windows (or fallback home path)."""
    if base_dir is not None:
        return base_dir / "logs"
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / APP_DIR_NAME / "logs"
    return Path.home() / ".ai_agent_beacon" / "logs"


def setup_logging(log_dir: Optional[Path] = None, level: int = logging.INFO) -> Path:
    """Configure rotating file logging and return the active log directory."""
    target_dir = log_dir if log_dir is not None else get_log_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    log_file = target_dir / LOG_FILE_NAME

    root_logger = logging.getLogger("ai_beacon")
    root_logger.setLevel(level)

    if not root_logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = RotatingFileHandler(
            log_file, maxBytes=1_048_576, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    return target_dir
