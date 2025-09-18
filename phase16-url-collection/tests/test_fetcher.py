"""
Unit tests for RSS fetcher functionality in Phase 16 URL Collection Module

Tests:
- RSS feed fetching with various response scenarios
- Mock HTTP responses and error handling
- Retry logic and exponential backoff
- Conditional requests (ETag, Last-Modified)
- Category-level parallel processing
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from lib.fetcher import RSSFetcher, RetryConfig, fetch_all_categories
from lib.models import Source, FetchResult
from tests.fixtures.mock_responses import MOCK_RESPONSES, ERROR_SCENARIOS, TEST_SCENARIOS


class MockResponse:
    """Mock aiohttp response for testing."""

    def __init__(self, status, headers=None, content="", raise_timeout=False):
        self.status = status
        self.headers = headers or {}
        self._content = content
        self._raise_timeout = raise_timeout

    async def text(self):
        if self._raise_timeout:
            import asyncio
            raise asyncio.TimeoutError("Mock timeout")
        return self._content

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


class MockSession:
    """Mock aiohttp session for testing."""

    def __init__(self, responses=None):
        self.responses = responses or MOCK_RESPONSES

    async def get(self, url, headers=None, timeout=None):
        if url in self.responses:
            response_data = self.responses[url]

            if response_data["status"] == "timeout":
                raise asyncio.TimeoutError("Mock timeout")

            return MockResponse(
                status=response_data["status"],
                headers=response_data["headers"],
                content=response_data["content"]
            )
        else:
            # Default to 404 for unknown URLs
            return MockResponse(
                status=404,
                headers={"Content-Type": "text/html"},
                content="<html><body>Not Found</body></html>"
            )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


class TestRSSFetcher:
    """Test suite for RSS fetcher functionality."""

    @pytest.fixture
    def sample_source(self):
        """Fixture providing a sample RSS source."""
        return Source(
            id=1,
            title="Test RSS Source",
            xml_url="https://example.com/feed.xml",
            html_url="https://example.com",
            category_id=1,
            enabled=True
        )

    @pytest.fixture
    def retry_config(self):
        """Fixture providing test retry configuration."""
        return RetryConfig(
            MAX_RETRIES=2,
            BASE_DELAY=0.1,  # Fast retries for testing
            BACKOFF_FACTOR=2,
            JITTER=0.0  # No jitter for predictable testing
        )

    @pytest.fixture
    def fetcher(self, retry_config):
        """Fixture providing configured RSS fetcher."""
        return RSSFetcher(
            timeout=5,
            retry_config=retry_config,
            user_agent="Phase16-Test/1.0"
        )

    @pytest.mark.asyncio
    async def test_successful_fetch(self, fetcher, sample_source):
        """Test successful RSS feed fetching."""
        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(sample_source)

        assert result.success is True
        assert result.status_code == 200
        assert result.source == sample_source
        assert len(result.entries) == 5  # Based on mock RSS response
        assert result.etag == '"test-etag-123"'
        assert result.last_modified == "Mon, 01 Jan 2024 12:00:00 GMT"

    @pytest.mark.asyncio
    async def test_304_not_modified(self, fetcher):
        """Test 304 Not Modified response handling."""
        source = Source(
            id=1,
            title="Cached Source",
            xml_url="https://example.com/cached-feed.xml",
            category_id=1,
            enabled=True,
            etag='"test-etag-123"',
            last_modified="Mon, 01 Jan 2024 12:00:00 GMT"
        )

        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)

        assert result.success is True
        assert result.status_code == 304
        assert result.was_modified is False
        assert len(result.entries) == 0

    @pytest.mark.asyncio
    async def test_server_error_with_retry(self, fetcher):
        """Test server error handling with retry logic."""
        source = Source(
            id=1,
            title="Error Source",
            xml_url="https://example.com/server-error.xml",
            category_id=1
        )

        start_time = time.time()
        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)
        duration = time.time() - start_time

        assert result.success is False
        assert result.status_code == 500
        assert result.error_message is not None
        assert "500" in result.error_message
        # Should have taken some time due to retries
        assert duration >= 0.1  # At least one retry delay

    @pytest.mark.asyncio
    async def test_timeout_handling(self, fetcher):
        """Test timeout error handling."""
        source = Source(
            id=1,
            title="Timeout Source",
            xml_url="https://example.com/timeout.xml",
            category_id=1
        )

        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)

        assert result.success is False
        assert "timeout" in result.error_message.lower()

    @pytest.mark.asyncio
    async def test_invalid_xml_handling(self, fetcher):
        """Test invalid XML content handling."""
        source = Source(
            id=1,
            title="Invalid XML Source",
            xml_url="https://example.com/invalid-xml.xml",
            category_id=1
        )

        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)

        # Should succeed HTTP-wise but fail parsing
        assert result.success is True  # HTTP was successful
        assert result.status_code == 200
        assert len(result.entries) == 0  # But no entries parsed

    @pytest.mark.asyncio
    async def test_404_not_found(self, fetcher):
        """Test 404 Not Found handling (non-retryable)."""
        source = Source(
            id=1,
            title="Not Found Source",
            xml_url="https://example.com/not-found.xml",
            category_id=1
        )

        start_time = time.time()
        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)
        duration = time.time() - start_time

        assert result.success is False
        assert result.status_code == 404
        # Should not retry 404 errors, so should be fast
        assert duration < 0.5

    @pytest.mark.asyncio
    async def test_conditional_request_headers(self, fetcher):
        """Test conditional request headers are sent correctly."""
        source = Source(
            id=1,
            title="Source with Cache Data",
            xml_url="https://example.com/feed.xml",
            category_id=1,
            etag='"existing-etag"',
            last_modified="Sat, 01 Jan 2024 00:00:00 GMT"
        )

        # Mock session to capture headers
        captured_headers = {}

        class HeaderCapturingSession(MockSession):
            async def get(self, url, headers=None, timeout=None):
                nonlocal captured_headers
                captured_headers = headers or {}
                return await super().get(url, headers, timeout)

        with patch('aiohttp.ClientSession', HeaderCapturingSession):
            await fetcher.fetch_feed(source)

        # Check conditional headers were sent
        assert 'If-None-Match' in captured_headers
        assert captured_headers['If-None-Match'] == '"existing-etag"'
        assert 'If-Modified-Since' in captured_headers
        assert captured_headers['If-Modified-Since'] == "Sat, 01 Jan 2024 00:00:00 GMT"

    @pytest.mark.asyncio
    async def test_user_agent_header(self, fetcher, sample_source):
        """Test User-Agent header is set correctly."""
        captured_headers = {}

        class HeaderCapturingSession(MockSession):
            async def get(self, url, headers=None, timeout=None):
                nonlocal captured_headers
                captured_headers = headers or {}
                return await super().get(url, headers, timeout)

        with patch('aiohttp.ClientSession', HeaderCapturingSession):
            await fetcher.fetch_feed(sample_source)

        assert 'User-Agent' in captured_headers
        assert "Phase16-Test/1.0" in captured_headers['User-Agent']

    @pytest.mark.asyncio
    async def test_retry_backoff_timing(self, fetcher):
        """Test retry backoff timing is correct."""
        source = Source(
            id=1,
            title="Retryable Error Source",
            xml_url="https://example.com/server-error.xml",
            category_id=1
        )

        start_time = time.time()
        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)
        total_duration = time.time() - start_time

        # With retry config: 0.1s + 0.2s = 0.3s minimum
        assert total_duration >= 0.3
        assert total_duration < 1.0  # But not too long

    @pytest.mark.asyncio
    async def test_fetch_duration_tracking(self, fetcher, sample_source):
        """Test fetch duration is tracked correctly."""
        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(sample_source)

        assert result.fetch_duration is not None
        assert result.fetch_duration > 0
        assert result.fetch_duration < 5.0  # Should be reasonably fast

    def test_retry_config_validation(self):
        """Test retry configuration validation."""
        # Test valid config
        config = RetryConfig(MAX_RETRIES=3, BASE_DELAY=1.0)
        assert config.MAX_RETRIES == 3
        assert config.BASE_DELAY == 1.0

        # Test status code sets
        assert 500 in config.RETRYABLE_STATUS
        assert 404 in config.NON_RETRYABLE_STATUS
        assert 200 not in config.RETRYABLE_STATUS
        assert 200 not in config.NON_RETRYABLE_STATUS

    @pytest.mark.asyncio
    async def test_empty_rss_feed(self, fetcher):
        """Test handling of empty RSS feeds."""
        source = Source(
            id=1,
            title="Empty Source",
            xml_url="https://example.com/empty.xml",
            category_id=1
        )

        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)

        assert result.success is True
        assert result.status_code == 200
        assert len(result.entries) == 0

    @pytest.mark.asyncio
    async def test_large_feed_handling(self, fetcher):
        """Test handling of large RSS feeds."""
        source = Source(
            id=1,
            title="Large Source",
            xml_url="https://example.com/large-feed.xml",
            category_id=1
        )

        with patch('aiohttp.ClientSession', MockSession):
            result = await fetcher.fetch_feed(source)

        assert result.success is True
        assert result.status_code == 200
        # Should handle large content without issues
        assert len(result.entries) > 0


class TestCategoryFetching:
    """Test suite for category-level parallel fetching."""

    @pytest.fixture
    def test_sources(self):
        """Fixture providing test sources grouped by category."""
        return {
            1: [
                Source(id=1, title="Source 1", xml_url="https://example.com/feed.xml", category_id=1),
                Source(id=2, title="Source 2", xml_url="https://example.com/cached-feed.xml", category_id=1),
            ],
            2: [
                Source(id=3, title="Source 3", xml_url="https://example.com/server-error.xml", category_id=2),
                Source(id=4, title="Source 4", xml_url="https://example.com/not-found.xml", category_id=2),
            ]
        }

    @pytest.mark.asyncio
    async def test_fetch_all_categories(self, test_sources):
        """Test parallel fetching across categories."""
        fetcher = RSSFetcher(timeout=5)

        with patch('aiohttp.ClientSession', MockSession):
            results = await fetch_all_categories(
                sources_by_category=test_sources,
                concurrency_per_category=1,
                fetcher=fetcher
            )

        # Should get results for all categories
        assert len(results) == 2
        assert 1 in results
        assert 2 in results

        # Check results for category 1
        cat1_results = results[1]
        assert len(cat1_results) == 2

        # Check results for category 2
        cat2_results = results[2]
        assert len(cat2_results) == 2

    @pytest.mark.asyncio
    async def test_category_error_isolation(self, test_sources):
        """Test that errors in one category don't affect others."""
        fetcher = RSSFetcher(timeout=5)

        # Mock session that fails for category 2
        class FailingSession(MockSession):
            async def get(self, url, headers=None, timeout=None):
                if "server-error" in url:
                    raise Exception("Simulated network error")
                return await super().get(url, headers, timeout)

        with patch('aiohttp.ClientSession', FailingSession):
            results = await fetch_all_categories(
                sources_by_category=test_sources,
                concurrency_per_category=1,
                fetcher=fetcher
            )

        # Should still get results for both categories
        assert len(results) == 2

        # Category 1 should succeed
        cat1_results = results[1]
        assert len(cat1_results) == 2
        assert any(r.success for r in cat1_results)

        # Category 2 should have failures but still return results
        cat2_results = results[2]
        assert len(cat2_results) == 2

    @pytest.mark.asyncio
    async def test_concurrency_per_category(self):
        """Test concurrency limiting within categories."""
        # Create sources that would help test concurrency
        sources = {
            1: [
                Source(id=i, title=f"Source {i}", xml_url=f"https://example.com/feed{i}.xml", category_id=1)
                for i in range(1, 6)  # 5 sources
            ]
        }

        # Mock session that tracks concurrent requests
        concurrent_requests = 0
        max_concurrent = 0

        class ConcurrencyTrackingSession(MockSession):
            async def get(self, url, headers=None, timeout=None):
                nonlocal concurrent_requests, max_concurrent
                concurrent_requests += 1
                max_concurrent = max(max_concurrent, concurrent_requests)

                # Simulate some processing time
                await asyncio.sleep(0.1)

                try:
                    return await super().get(url, headers, timeout)
                finally:
                    concurrent_requests -= 1

        fetcher = RSSFetcher(timeout=5)

        with patch('aiohttp.ClientSession', ConcurrencyTrackingSession):
            await fetch_all_categories(
                sources_by_category=sources,
                concurrency_per_category=2,  # Limit to 2 concurrent
                fetcher=fetcher
            )

        # Should not exceed concurrency limit
        assert max_concurrent <= 2

    @pytest.mark.asyncio
    async def test_empty_category_handling(self):
        """Test handling of empty categories."""
        empty_sources = {}
        fetcher = RSSFetcher(timeout=5)

        with patch('aiohttp.ClientSession', MockSession):
            results = await fetch_all_categories(
                sources_by_category=empty_sources,
                concurrency_per_category=1,
                fetcher=fetcher
            )

        # Should handle empty gracefully
        assert isinstance(results, dict)
        assert len(results) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])