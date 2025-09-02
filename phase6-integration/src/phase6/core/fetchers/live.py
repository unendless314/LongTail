"""
Live HTTP fetcher using requests library.
"""

import os
import time
from .base import BaseFetcher
from ..contracts import FetchResult, FetchStatus, DEFAULT_USER_AGENT
from ..rate_limit import get_rate_limiter


class LiveFetcher(BaseFetcher):
    """Real HTTP fetcher using requests library."""
    
    def __init__(self):
        self.user_agent = os.getenv("USER_AGENT", DEFAULT_USER_AGENT)
        self.timeout_s = int(os.getenv("CRAWL_TIMEOUT_S", "30"))
        self.max_html_bytes = int(os.getenv("MAX_HTML_BYTES", "500000"))
        self.retry_max = int(os.getenv("RETRY_MAX", "3"))
        self.allowed_types = set(t.strip() for t in os.getenv(
            "ALLOWED_CONTENT_TYPES", "text/html,application/xhtml+xml,text/plain"
        ).split(",") if t.strip())
        self.rate_limiter = get_rate_limiter()
        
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
        
        # Check robots.txt first (import via crawler module to preserve test patching)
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
        
        # Check rate limiting
        if not self.rate_limiter.can_fetch(url):
            delay = self.rate_limiter.get_delay_seconds(url)
            time.sleep(delay)
        
        # Record the request for rate limiting
        self.rate_limiter.record_request(url)
        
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
                
                # Handle status codes first
                if response.status_code == 200:
                    # Check content type only for successful responses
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
                elif response.status_code == 429:
                    # Rate limited - check for Retry-After header
                    retry_after = response.headers.get('Retry-After')
                    if retry_after and attempt < self.retry_max - 1:
                        try:
                            # Retry-After can be seconds or HTTP date
                            if retry_after.isdigit():
                                sleep_time = int(retry_after)
                            else:
                                # Parse HTTP date (simplified)
                                sleep_time = 60  # Default to 1 minute
                            
                            # Cap retry delay to reasonable bounds
                            sleep_time = min(sleep_time, 300)  # Max 5 minutes
                            time.sleep(sleep_time)
                            continue
                        except (ValueError, TypeError):
                            # Fall through to normal retry logic
                            pass
                    
                    # If no Retry-After or final attempt, treat as retriable error
                    if attempt == self.retry_max - 1:
                        return FetchResult(
                            success=False,
                            url=url,
                            final_url=response.url,
                            status_code=response.status_code,
                            content_type=main_type,
                            error_message=f"HTTP {response.status_code}: Too Many Requests",
                            fetch_status=FetchStatus.NETWORK_ERROR,  # Treat as temporary network error
                            robots_allowed=True,
                            duration_ms=duration_ms
                        )
                    else:
                        continue  # Retry with exponential backoff
                elif response.status_code >= 500:
                    # Server errors - retry
                    if attempt == self.retry_max - 1:
                        return FetchResult(
                            success=False,
                            url=url,
                            final_url=response.url,
                            status_code=response.status_code,
                            content_type=main_type,
                            error_message=f"HTTP {response.status_code}: Server Error",
                            fetch_status=FetchStatus.NETWORK_ERROR,
                            robots_allowed=True,
                            duration_ms=duration_ms
                        )
                    else:
                        continue  # Retry with exponential backoff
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
                        
            except self.requests.exceptions.Timeout:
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
            except self.requests.exceptions.RequestException as e:
                last_error = f"Network error: {str(e)}"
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
                        fetch_status=FetchStatus.UNKNOWN_ERROR,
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
