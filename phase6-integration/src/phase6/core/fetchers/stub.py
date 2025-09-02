"""
Stub HTTP fetcher for testing without network calls.
"""

import os
import time
from .base import BaseFetcher
from ..contracts import FetchResult, FetchStatus, DEFAULT_USER_AGENT


class StubFetcher(BaseFetcher):
    """Stub HTTP fetcher for testing without network calls."""
    
    def __init__(self):
        self.user_agent = os.getenv("USER_AGENT", DEFAULT_USER_AGENT)
        self.timeout_s = int(os.getenv("CRAWL_TIMEOUT_S", "30"))
        self.max_html_bytes = int(os.getenv("MAX_HTML_BYTES", "500000"))
        self.allowed_types = set(t.strip() for t in os.getenv(
            "ALLOWED_CONTENT_TYPES", "text/html,application/xhtml+xml,text/plain"
        ).split(",") if t.strip())
    
    def fetch(self, url: str) -> FetchResult:
        """Simulate HTTP fetch with deterministic results."""
        start_time = time.time()
        
        # Check robots.txt (even in stub mode for testing)
        # Import via crawler module to preserve test patching behavior
        from .. import crawler as _crawler
        robots_allowed = _crawler.check_robots_allowed(url, self.user_agent)
        
        if not robots_allowed:
            duration_ms = int((time.time() - start_time) * 1000)
            return FetchResult(
                success=False,
                url=url,
                final_url=url,
                status_code=403,
                error_message="Blocked by robots.txt",
                fetch_status=FetchStatus.ROBOTS_BLOCKED,
                robots_allowed=False,
                duration_ms=duration_ms
            )
        
        # Simulate successful fetch with stub content
        stub_content = f"<html><head><title>Stub Content</title></head><body><h1>Test Article</h1><p>This is stub content for URL: {url}</p></body></html>"
        content_bytes = stub_content.encode('utf-8')
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        return FetchResult(
            success=True,
            url=url,
            final_url=url,
            status_code=200,
            content_type="text/html",
            content_bytes=content_bytes,
            fetch_status=FetchStatus.SUCCESS,
            robots_allowed=True,
            duration_ms=duration_ms,
            bytes_downloaded=len(content_bytes)
        )
