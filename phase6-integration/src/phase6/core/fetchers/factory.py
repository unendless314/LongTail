"""
Fetcher factory for Phase 6 crawler system.
"""

import os
import logging
from .stub import StubFetcher
from .live import LiveFetcher
from .crawl4ai import Crawl4AIFetcher

logger = logging.getLogger(__name__)


def create_fetcher():
    """Factory function to create appropriate fetcher based on CRAWL_MODE."""
    crawl_mode = os.getenv("CRAWL_MODE", "stub")
    
    if crawl_mode == "stub":
        return StubFetcher()
    elif crawl_mode == "live":
        return LiveFetcher()
    elif crawl_mode == "crawl4ai":
        fetcher = Crawl4AIFetcher()
        if not fetcher.crawl4ai_available:
            logger.warning("Crawl4AI not available, falling back to live mode")
            return LiveFetcher()
        return fetcher
    else:
        logger.warning(f"Unknown CRAWL_MODE: {crawl_mode}, falling back to stub")
        return StubFetcher()