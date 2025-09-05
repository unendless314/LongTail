#!/usr/bin/env python3
"""
Centralized logging setup.

Reads logging config via Config and initializes both file and console handlers.
Ensures the logs directory exists and uses rotation by size.
"""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional

try:
    # Lazy import through utils.config_loader to avoid path issues
    from .config_loader import get_config
except Exception:  # fallback if relative import fails when executed differently
    from utils.config_loader import get_config  # type: ignore


def setup_logging(level_override: Optional[str] = None) -> None:
    cfg = get_config()
    log_cfg = cfg.get_logging_config()

    level_name = (level_override or log_cfg.get('level') or 'INFO').upper()
    level = getattr(logging, level_name, logging.INFO)

    log_file = Path(log_cfg.get('file', 'logs/system.log'))
    log_file.parent.mkdir(parents=True, exist_ok=True)

    max_bytes = int(log_cfg.get('max_size_mb', 10)) * 1024 * 1024
    backup_count = int(log_cfg.get('backup_count', 5))

    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)s | %(name)s | %(message)s'
    )

    handlers = []

    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=max_bytes, backupCount=backup_count, encoding='utf-8'
    )
    file_handler.setFormatter(formatter)
    handlers.append(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    handlers.append(console_handler)

    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers in repeated calls
    root.handlers.clear()
    for h in handlers:
        root.addHandler(h)

    logging.getLogger(__name__).info(
        f"Logging initialized: level={level_name}, file={str(log_file)}"
    )

