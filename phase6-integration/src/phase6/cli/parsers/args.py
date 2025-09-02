"""
Shared argument parsing and validation utilities.

Provides common validation functions that can be used by both
argparse and Click-based CLI implementations.
"""

import os
from typing import List


def validate_steps(steps_str: str) -> List[int]:
    """
    Validate and parse steps string.
    
    Args:
        steps_str: Comma-separated steps (e.g., "1,2,3")
        
    Returns:
        List of valid step numbers
        
    Raises:
        SystemExit: If steps are invalid
    """
    try:
        raw = [s.strip() for s in steps_str.split(",")]
        steps = [int(s) for s in raw]
        # Reject any value outside allowed set instead of silently filtering
        allowed = {1, 2, 3}
        invalid = [s for s in steps if s not in allowed]
        if invalid:
            raise SystemExit("Error: --steps must be a contiguous sequence using only 1,2,3")
        if not steps:
            raise ValueError
        # Ensure strictly increasing and contiguous
        if steps != sorted(steps):
            raise SystemExit("Error: --steps must be a contiguous sequence in increasing order (e.g., '1,2' or '2,3')")
        if (max(steps) - min(steps) + 1) != len(steps):
            raise SystemExit("Error: --steps must be a contiguous sequence (e.g., '1,2' or '2,3' or '1,2,3')")
        return steps
    except ValueError:
        raise SystemExit("Error: --steps must contain valid integers separated by commas")


def validate_crawl_mode(crawl_mode: str) -> str:
    """
    Validate crawl mode value.
    
    Args:
        crawl_mode: Crawl mode string
        
    Returns:
        Validated crawl mode
        
    Raises:
        SystemExit: If crawl mode is invalid
    """
    if crawl_mode not in ["stub", "live", "crawl4ai"]:
        raise SystemExit("Error: --crawl-mode must be one of: stub, live, crawl4ai")
    return crawl_mode


def get_export_format_default() -> str:
    """Get default export format from environment."""
    return os.getenv("CLI_EXPORT_FORMAT", "none")


def get_crawl_mode_default() -> str:
    """Get default crawl mode from environment."""
    return os.getenv("CRAWL_MODE", "stub")
