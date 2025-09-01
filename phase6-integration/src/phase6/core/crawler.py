"""
HTTP content fetcher with retry logic, rate limiting, and robots.txt compliance.
"""
import os
import time
import logging
from typing import Optional, Dict, Set
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from .contracts import FetchResult, FetchStatus, CrawlMode, DEFAULT_USER_AGENT, ALLOWED_CONTENT_TYPES

logger = logging.getLogger(__name__)

# Global robots cache to avoid repeated requests to same domain
_robots_cache: Dict[str, RobotFileParser] = {}


def get_robots_parser(url: str) -> Optional[RobotFileParser]:
    """Get robots.txt parser for domain, cached."""
    try:
        parsed = urlparse(url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        
        if domain not in _robots_cache:
            rp = RobotFileParser()
            robots_url = urljoin(domain, "/robots.txt")
            rp.set_url(robots_url)
            try:
                rp.read()
                _robots_cache[domain] = rp
            except Exception as e:
                logger.debug(f"Failed to fetch robots.txt for {domain}: {e}")
                # Create permissive parser on failure
                rp = RobotFileParser()
                rp.set_url(robots_url)
                _robots_cache[domain] = rp
        
        return _robots_cache[domain]
    except Exception as e:
        logger.debug(f"Error processing robots.txt for {url}: {e}")
        return None


def check_robots_allowed(url: str, user_agent: str = DEFAULT_USER_AGENT) -> bool:
    """Check if robots.txt allows fetching the URL."""
    respect_robots = os.getenv("RESPECT_ROBOTS_TXT", "1").lower() in {"1", "true", "yes"}
    if not respect_robots:
        return True
        
    try:
        rp = get_robots_parser(url)
        if rp is None:
            return True  # Default to allowed if can't check
        return rp.can_fetch(user_agent, url)
    except Exception as e:
        logger.debug(f"Error checking robots.txt for {url}: {e}")
        return True  # Default to allowed on error


class StubFetcher:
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
        robots_allowed = check_robots_allowed(url, self.user_agent)
        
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


class LiveFetcher:
    """Real HTTP fetcher using requests library."""
    
    def __init__(self):
        self.user_agent = os.getenv("USER_AGENT", DEFAULT_USER_AGENT)
        self.timeout_s = int(os.getenv("CRAWL_TIMEOUT_S", "30"))
        self.max_html_bytes = int(os.getenv("MAX_HTML_BYTES", "500000"))
        self.retry_max = int(os.getenv("RETRY_MAX", "3"))
        self.allowed_types = set(t.strip() for t in os.getenv(
            "ALLOWED_CONTENT_TYPES", "text/html,application/xhtml+xml,text/plain"
        ).split(",") if t.strip())
        
        # Import requests here to allow graceful degradation
        try:
            import requests
            self.requests = requests
            self.session = requests.Session()
            self.session.headers.update({"User-Agent": self.user_agent})
        except ImportError:
            self.requests = None
            self.session = None
    
    def fetch(self, url: str) -> FetchResult:
        """Perform real HTTP fetch with retries."""
        if self.session is None:
            return FetchResult(
                success=False,
                url=url,
                final_url=url,
                status_code=0,
                error_message="requests library not available. Install with: pip install requests",
                fetch_status=FetchStatus.UNKNOWN_ERROR,
                robots_allowed=True,
                duration_ms=0
            )
        
        start_time = time.time()
        
        # Check robots.txt first
        robots_allowed = check_robots_allowed(url, self.user_agent)
        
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
        
        # Retry logic
        last_error = None
        for attempt in range(self.retry_max):
            try:
                response = self.session.get(
                    url,
                    timeout=self.timeout_s,
                    stream=True,  # Stream to check content-type and size
                    allow_redirects=True
                )
                
                # Check content type
                content_type = response.headers.get('content-type', '').lower()
                main_type = content_type.split(';')[0].strip()
                
                if main_type not in self.allowed_types:
                    duration_ms = int((time.time() - start_time) * 1000)
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=response.url,
                        status_code=response.status_code,
                        content_type=main_type,
                        error_message=f"Content type not allowed: {main_type}",
                        fetch_status=FetchStatus.INVALID_CONTENT_TYPE,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
                
                # Stream content with size limit
                content_chunks = []
                bytes_downloaded = 0
                
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        bytes_downloaded += len(chunk)
                        if bytes_downloaded > self.max_html_bytes:
                            duration_ms = int((time.time() - start_time) * 1000)
                            return FetchResult(
                                success=False,
                                url=url,
                                final_url=response.url,
                                status_code=response.status_code,
                                content_type=main_type,
                                error_message=f"Content too large: {bytes_downloaded} bytes",
                                fetch_status=FetchStatus.TOO_LARGE,
                                robots_allowed=True,
                                duration_ms=duration_ms,
                                bytes_downloaded=bytes_downloaded
                            )
                        content_chunks.append(chunk)
                
                content_bytes = b''.join(content_chunks)
                duration_ms = int((time.time() - start_time) * 1000)
                
                if response.status_code == 200:
                    return FetchResult(
                        success=True,
                        url=url,
                        final_url=response.url,
                        status_code=response.status_code,
                        content_type=main_type,
                        content_bytes=content_bytes,
                        fetch_status=FetchStatus.SUCCESS,
                        robots_allowed=True,
                        duration_ms=duration_ms,
                        bytes_downloaded=bytes_downloaded
                    )
                elif response.status_code == 404:
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=response.url,
                        status_code=response.status_code,
                        content_type=main_type,
                        error_message=f"HTTP {response.status_code}: Not Found",
                        fetch_status=FetchStatus.NOT_FOUND,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
                elif response.status_code == 403:
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=response.url,
                        status_code=response.status_code,
                        content_type=main_type,
                        error_message=f"HTTP {response.status_code}: Forbidden",
                        fetch_status=FetchStatus.FORBIDDEN,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
                else:
                    # Other status codes - retry if not final attempt
                    if attempt == self.retry_max - 1:
                        return FetchResult(
                            success=False,
                            url=url,
                            final_url=response.url,
                            status_code=response.status_code,
                            content_type=main_type,
                            error_message=f"HTTP {response.status_code}",
                            fetch_status=FetchStatus.UNKNOWN_ERROR,
                            robots_allowed=True,
                            duration_ms=duration_ms
                        )
                    else:
                        continue
                        
            except self.requests.Timeout:
                last_error = "Request timeout"
                if attempt == self.retry_max - 1:
                    duration_ms = int((time.time() - start_time) * 1000)
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=url,
                        status_code=0,
                        error_message="Request timeout",
                        fetch_status=FetchStatus.TIMEOUT,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
            except Exception as e:
                last_error = str(e)
                if attempt == self.retry_max - 1:
                    duration_ms = int((time.time() - start_time) * 1000)
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=url,
                        status_code=0,
                        error_message=str(e),
                        fetch_status=FetchStatus.NETWORK_ERROR,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
            
            # Exponential backoff before retry
            if attempt < self.retry_max - 1:
                backoff_ms = int(os.getenv("RETRY_BACKOFF_MS", "1000"))
                time.sleep((backoff_ms * (2 ** attempt)) / 1000.0)
        
        # Should not reach here
        duration_ms = int((time.time() - start_time) * 1000)
        return FetchResult(
            success=False,
            url=url,
            final_url=url,
            status_code=0,
            error_message=last_error or "Unknown error",
            fetch_status=FetchStatus.UNKNOWN_ERROR,
            robots_allowed=True,
            duration_ms=duration_ms
        )


def create_fetcher() -> "StubFetcher | LiveFetcher":
    """Factory function to create appropriate fetcher based on CRAWL_MODE."""
    crawl_mode = os.getenv("CRAWL_MODE", "stub")
    
    if crawl_mode == "stub":
        return StubFetcher()
    elif crawl_mode == "live":
        return LiveFetcher()
    elif crawl_mode == "crawl4ai":
        # Explicitly mark as planned to avoid silent fallback confusion
        logger.warning("CRAWL_MODE=crawl4ai is not implemented yet; falling back to stub mode")
        return StubFetcher()
    else:
        logger.warning(f"Unknown CRAWL_MODE: {crawl_mode}, falling back to stub")
        return StubFetcher()
