"""
Domain-based rate limiting utilities for Phase 6 crawler.

Provides thread-safe, sliding window rate limiting per domain.
"""

import os
import time
import threading
from collections import defaultdict, deque
from typing import Optional, Dict, Deque
from urllib.parse import urlparse

import logging

logger = logging.getLogger(__name__)

# Global rate limiter instance for thread-safe domain rate limiting
_rate_limiter: Optional['DomainRateLimiter'] = None


def get_domain_key(url: str) -> str:
    """Extract eTLD+1 domain key for rate limiting."""
    try:
        parsed = urlparse(url)
        # Simple eTLD+1 approximation - could be enhanced with proper eTLD library
        parts = parsed.netloc.lower().split('.')
        if len(parts) >= 2:
            return f"{parts[-2]}.{parts[-1]}"
        return parsed.netloc.lower()
    except Exception:
        return "unknown"


class DomainRateLimiter:
    """Thread-safe per-domain rate limiter using sliding window."""
    
    def __init__(self, window_seconds: int = 60, max_requests_per_window: int = 30):
        """
        Initialize rate limiter.
        
        Args:
            window_seconds: Time window for rate limiting
            max_requests_per_window: Maximum requests allowed per domain per window
        """
        self.window_seconds = window_seconds
        self.max_requests_per_window = max_requests_per_window
        self._domain_requests: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
    
    def can_fetch(self, url: str) -> bool:
        """Check if we can fetch from this domain without exceeding rate limit."""
        domain = get_domain_key(url)
        now = time.time()
        
        with self._lock:
            requests = self._domain_requests[domain]
            
            # Remove old requests outside window
            while requests and requests[0] < now - self.window_seconds:
                requests.popleft()
            
            # Check if we can make another request
            return len(requests) < self.max_requests_per_window
    
    def record_request(self, url: str) -> None:
        """Record a request for rate limiting tracking."""
        domain = get_domain_key(url)
        now = time.time()
        
        with self._lock:
            self._domain_requests[domain].append(now)
    
    def get_delay_seconds(self, url: str) -> float:
        """Get recommended delay before next request to this domain."""
        domain = get_domain_key(url)
        base_delay = float(os.getenv("CRAWLER_DELAY", "1.0"))
        
        with self._lock:
            requests = self._domain_requests[domain]
            if not requests:
                return base_delay
            
            # If we're at limit, calculate delay based on oldest request
            if len(requests) >= self.max_requests_per_window:
                oldest_request = requests[0]
                time_to_expire = (oldest_request + self.window_seconds) - time.time()
                return max(base_delay, time_to_expire + 0.1)
            
            return base_delay


def get_rate_limiter() -> DomainRateLimiter:
    """Get or create global rate limiter instance."""
    global _rate_limiter
    if _rate_limiter is None:
        window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
        max_requests = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "30"))
        _rate_limiter = DomainRateLimiter(window_seconds, max_requests)
    return _rate_limiter