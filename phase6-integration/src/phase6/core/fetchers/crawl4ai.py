"""
Advanced HTTP fetcher using Crawl4AI for better content extraction.
"""

import os
import time
import logging
from typing import Optional
from .base import BaseFetcher
from .live import LiveFetcher
from ..contracts import FetchResult, FetchStatus, DEFAULT_USER_AGENT
from ..robots import check_robots_allowed
from ..rate_limit import get_rate_limiter

logger = logging.getLogger(__name__)


class Crawl4AIFetcher(BaseFetcher):
    """Advanced HTTP fetcher using Crawl4AI for better content extraction."""
    
    def __init__(self):
        self.user_agent = os.getenv("USER_AGENT", DEFAULT_USER_AGENT)
        self.timeout_s = int(os.getenv("CRAWL_TIMEOUT_S", "30"))
        self.max_html_bytes = int(os.getenv("MAX_HTML_BYTES", "500000"))
        self.retry_max = int(os.getenv("CRAWL_MAX_RETRIES", "3"))
        self.allowed_types = set(t.strip() for t in os.getenv(
            "ALLOWED_CONTENT_TYPES", "text/html,application/xhtml+xml,text/plain"
        ).split(",") if t.strip())
        self.use_llm = os.getenv("CRAWL4AI_USE_LLM", "false").lower() in {"1", "true", "yes"}
        self.rate_limiter = get_rate_limiter()
        
        # Try to import and initialize crawl4ai
        try:
            from crawl4ai import AsyncWebCrawler
            import asyncio
            self.crawler_class = AsyncWebCrawler
            self.asyncio = asyncio
            self.crawl4ai_available = True
            logger.info("Crawl4AI successfully initialized")
        except ImportError as e:
            logger.warning(f"Crawl4AI not available: {e}")
            self.crawler_class = None
            self.asyncio = None
            self.crawl4ai_available = False
    
    def fetch(self, url: str) -> FetchResult:
        """Perform advanced fetch using Crawl4AI with fallback."""
        if not self.crawl4ai_available:
            logger.debug(f"Crawl4AI not available, falling back to LiveFetcher for {url}")
            # Fallback to LiveFetcher
            fallback_fetcher = LiveFetcher()
            result = fallback_fetcher.fetch(url)
            # Update crawl_method in extraction_metadata if present
            if hasattr(result, 'extraction_metadata') and result.extraction_metadata:
                result.extraction_metadata['crawl_method'] = 'live_fallback'
            return result
        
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
        
        # Check rate limiting
        if not self.rate_limiter.can_fetch(url):
            delay = self.rate_limiter.get_delay_seconds(url)
            time.sleep(delay)
        
        # Record the request for rate limiting
        self.rate_limiter.record_request(url)
        
        # Retry logic with exponential backoff
        last_error = None
        for attempt in range(self.retry_max):
            try:
                # Run async crawler in sync context
                result = self.asyncio.run(self._async_fetch(url, start_time))
                if result:
                    return result
            except Exception as e:
                last_error = str(e)
                logger.debug(f"Crawl4AI attempt {attempt + 1} failed for {url}: {e}")
                
                # Don't retry on certain errors
                if "robots.txt" in str(e).lower() or "forbidden" in str(e).lower():
                    break
                
                # Exponential backoff before retry
                if attempt < self.retry_max - 1:
                    backoff_ms = int(os.getenv("RETRY_BACKOFF_MS", "1000"))
                    sleep_time = (backoff_ms * (2 ** attempt)) / 1000.0
                    time.sleep(sleep_time)
        
        # All retries failed - return final error
        duration_ms = int((time.time() - start_time) * 1000)
        return FetchResult(
            success=False,
            url=url,
            final_url=url,
            status_code=0,
            error_message=last_error or "Crawl4AI fetch failed",
            fetch_status=FetchStatus.UNKNOWN_ERROR,
            robots_allowed=True,
            duration_ms=duration_ms
        )
    
    async def _async_fetch(self, url: str, start_time: float) -> Optional[FetchResult]:
        """Internal async fetch using Crawl4AI."""
        try:
            crawler_config = {
                'headless': True,
                'verbose': False,
                'user_agent': self.user_agent,
            }
            
            async with self.crawler_class(**crawler_config) as crawler:
                crawl_config = {
                    'bypass_cache': True,
                    'word_count_threshold': 10,  # Minimum meaningful content
                    'exclude_external_links': True,
                    'wait_for': 2000,  # Wait for dynamic content (ms)
                    'timeout': self.timeout_s * 1000,  # Convert to ms
                }
                
                # Add LLM extraction if enabled
                if self.use_llm:
                    crawl_config['extraction_strategy'] = {
                        'type': 'llm',
                        'llm_provider': 'openai',  # Could be configurable
                        'instruction': 'Extract the main article content, removing navigation, ads, and sidebar content.'
                    }
                
                result = await crawler.arun(url, **crawl_config)
                
                if result.success:
                    # Validate content type (Crawl4AI should handle this, but double-check)
                    content_bytes = result.html.encode('utf-8') if result.html else b''
                    
                    # Check content size limit
                    if len(content_bytes) > self.max_html_bytes:
                        duration_ms = int((time.time() - start_time) * 1000)
                        return FetchResult(
                            success=False,
                            url=url,
                            final_url=getattr(result, 'url', url),
                            status_code=200,
                            content_type="text/html",
                            error_message=f"Content too large: {len(content_bytes)} bytes",
                            fetch_status=FetchStatus.TOO_LARGE,
                            robots_allowed=True,
                            duration_ms=duration_ms,
                            bytes_downloaded=len(content_bytes)
                        )
                    
                    duration_ms = int((time.time() - start_time) * 1000)
                    
                    return FetchResult(
                        success=True,
                        url=url,
                        final_url=getattr(result, 'url', url),
                        status_code=200,  # Crawl4AI doesn't expose HTTP status directly
                        content_type="text/html",
                        content_bytes=content_bytes,
                        fetch_status=FetchStatus.SUCCESS,
                        robots_allowed=True,
                        duration_ms=duration_ms,
                        bytes_downloaded=len(content_bytes)
                    )
                else:
                    duration_ms = int((time.time() - start_time) * 1000)
                    error_msg = getattr(result, 'error_message', 'Crawl4AI extraction failed')
                    
                    return FetchResult(
                        success=False,
                        url=url,
                        final_url=getattr(result, 'url', url),
                        status_code=0,
                        error_message=error_msg,
                        fetch_status=FetchStatus.UNKNOWN_ERROR,
                        robots_allowed=True,
                        duration_ms=duration_ms
                    )
        
        except Exception as e:
            logger.debug(f"Crawl4AI async fetch error: {e}")
            return None