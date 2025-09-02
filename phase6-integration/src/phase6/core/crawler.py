"""
HTTP content fetcher entry point for Phase 6.

This module provides a single entry point for creating fetchers,
delegating to the modularized fetchers package.
"""

from .fetchers import create_fetcher

# Re-export for backward compatibility
__all__ = ['create_fetcher']