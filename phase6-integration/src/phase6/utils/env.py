"""
Environment variable utilities for Phase 6.

Provides context managers and utilities for safely managing environment 
variables with automatic restoration and isolation.
"""

import os
from contextlib import contextmanager
from typing import Dict, Optional, Any


@contextmanager
def patched_env(env_vars: Dict[str, str]):
    """
    Context manager to temporarily set environment variables.
    
    Automatically saves current values and restores them when exiting
    the context, even if an exception occurs.
    
    Args:
        env_vars: Dictionary of environment variable names and values to set
        
    Example:
        with patched_env({"CRAWL_MODE": "stub", "CONCURRENT_REQUESTS": "4"}):
            # Environment variables are set
            process_with_custom_env()
        # Environment variables are automatically restored
    """
    old_values = {}
    
    # Save current values
    for key, value in env_vars.items():
        old_values[key] = os.environ.get(key)
        os.environ[key] = value
    
    try:
        yield
    finally:
        # Restore previous values
        for key, old_value in old_values.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value


def get_env_with_fallback(key: str, fallback: str, cast_type: type = str) -> Any:
    """
    Get environment variable with fallback value and type casting.
    
    Args:
        key: Environment variable name
        fallback: Fallback value if not found
        cast_type: Type to cast the value to (str, int, bool, float)
        
    Returns:
        Environment variable value cast to specified type
        
    Example:
        timeout = get_env_with_fallback("CRAWL_TIMEOUT_S", "30", int)
        debug_mode = get_env_with_fallback("DEBUG_MODE", "false", bool)
    """
    value = os.environ.get(key, str(fallback))
    
    if cast_type == bool:
        return value.lower() in ('true', '1', 'yes', 'on')
    elif cast_type == int:
        return int(value)
    elif cast_type == float:
        return float(value)
    else:
        return str(value)


def get_required_env(key: str, cast_type: type = str) -> Any:
    """
    Get required environment variable, raising error if not found.
    
    Args:
        key: Environment variable name
        cast_type: Type to cast the value to
        
    Returns:
        Environment variable value cast to specified type
        
    Raises:
        RuntimeError: If environment variable is not set
    """
    value = os.environ.get(key)
    if value is None:
        raise RuntimeError(f"Required environment variable not set: {key}")
    
    if cast_type == bool:
        return value.lower() in ('true', '1', 'yes', 'on')
    elif cast_type == int:
        return int(value)
    elif cast_type == float:
        return float(value)
    else:
        return str(value)


class EnvSnapshot:
    """
    Utility to capture and restore environment variable snapshots.
    
    Useful for testing and ensuring clean environment state.
    """
    
    def __init__(self, keys: Optional[list] = None):
        """
        Initialize environment snapshot.
        
        Args:
            keys: Specific environment variable keys to track. 
                 If None, tracks all environment variables.
        """
        self.keys = keys
        self.snapshot = {}
        self.capture()
    
    def capture(self):
        """Capture current environment state."""
        if self.keys:
            self.snapshot = {key: os.environ.get(key) for key in self.keys}
        else:
            self.snapshot = dict(os.environ)
    
    def restore(self):
        """Restore environment to captured state."""
        if self.keys:
            # Restore only tracked keys
            for key in self.keys:
                old_value = self.snapshot.get(key)
                if old_value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = old_value
        else:
            # Full environment restore
            os.environ.clear()
            os.environ.update(self.snapshot)
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - automatically restore."""
        self.restore()