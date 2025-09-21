#!/usr/bin/env python3
"""
Internal package for configuration internals.

Exposes core Config primitives and CLI tools for use by the thin
top-level config.py wrapper to preserve backwards compatibility.
"""

from .core import Config, ConfigError, get_config  # re-export
from .cli_tools import setup_api_keys, init_env_file, check_status  # re-export

__all__ = [
    "Config",
    "ConfigError",
    "get_config",
    "setup_api_keys",
    "init_env_file",
    "check_status",
]

