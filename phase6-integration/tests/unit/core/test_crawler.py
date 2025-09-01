"""
Unit tests for src.phase6.core.crawler module.

Tests HTTP fetching, robots.txt compliance, retry logic, and error handling.
"""
import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.core.crawler import (
    StubFetcher, LiveFetcher, create_fetcher,
    check_robots_allowed, get_robots_parser, _robots_cache
)
from src.phase6.core.contracts import FetchStatus, CrawlMode


class TestStubFetcher:
    """Test stub HTTP fetcher for network-free testing."""
    
    def setup_method(self):
        """Setup test environment."""
        # Clear robots cache
        _robots_cache.clear()
        
        # Set stub environment
        self.test_env = os.environ.copy()
        self.test_env.update({
            "CRAWL_MODE": "stub",
            "CRAWL_TIMEOUT_S": "10",
            "MAX_HTML_BYTES": "100000",
            "RESPECT_ROBOTS_TXT": "1",
            "USER_AGENT": "TestAgent/1.0"
        })
    
    @patch.dict(os.environ, {"CRAWL_MODE": "stub", "RESPECT_ROBOTS_TXT": "0"})
    def test_stub_fetch_success(self):
        """Test successful stub fetch."""
        fetcher = StubFetcher()
        result = fetcher.fetch("https://example.com/test")
        
        assert result.success is True
        assert result.status_code == 200
        assert result.url == "https://example.com/test"
        assert result.final_url == "https://example.com/test"
        assert result.fetch_status == FetchStatus.SUCCESS
        assert result.content_type == "text/html"
        assert result.content_bytes is not None
        assert b"Stub Content" in result.content_bytes
        assert result.robots_allowed is True
        assert result.duration_ms >= 0
        assert result.bytes_downloaded > 0
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1"})
    @patch('src.phase6.core.crawler.get_robots_parser')
    def test_stub_fetch_robots_blocked(self, mock_get_robots):
        """Test stub fetch blocked by robots.txt."""
        # Mock robots parser to deny access
        mock_rp = Mock()
        mock_rp.can_fetch.return_value = False
        mock_get_robots.return_value = mock_rp
        
        fetcher = StubFetcher()
        result = fetcher.fetch("https://example.com/blocked")
        
        assert result.success is False
        assert result.status_code == 403
        assert result.fetch_status == FetchStatus.ROBOTS_BLOCKED
        assert result.robots_allowed is False
        assert result.error_message == "Blocked by robots.txt"
    
    def test_stub_fetch_deterministic(self):
        """Test stub fetcher produces consistent results."""
        with patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "0"}):
            fetcher = StubFetcher()
            
            result1 = fetcher.fetch("https://test.com/article")
            result2 = fetcher.fetch("https://test.com/article")
            
            assert result1.content_bytes == result2.content_bytes
            assert result1.final_url == result2.final_url
            assert result1.status_code == result2.status_code


class TestLiveFetcher:
    """Test live HTTP fetcher with mocked network calls."""
    
    def setup_method(self):
        """Setup test environment."""
        _robots_cache.clear()
        
        self.test_env = os.environ.copy()
        self.test_env.update({
            "CRAWL_MODE": "live",
            "CRAWL_TIMEOUT_S": "5",
            "MAX_HTML_BYTES": "50000",
            "RETRY_MAX": "2",
            "RESPECT_ROBOTS_TXT": "1",
            "ALLOWED_CONTENT_TYPES": "text/html,text/plain"
        })
    
    @patch.dict(os.environ, {"CRAWL_MODE": "live", "RESPECT_ROBOTS_TXT": "0"})
    def test_live_fetch_requests_unavailable(self):
        """Test live fetcher handles missing requests library."""
        # Create fetcher and manually set requests = None
        fetcher = LiveFetcher()
        fetcher.requests = None
        fetcher.session = None
        
        result = fetcher.fetch("https://example.com/test")
        
        assert result.success is False
        assert result.status_code == 0
        assert result.fetch_status == FetchStatus.UNKNOWN_ERROR
        assert "requests library not available" in result.error_message
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1"})
    @patch('src.phase6.core.crawler.check_robots_allowed')
    def test_live_fetch_robots_blocked(self, mock_check_robots):
        """Test live fetch respects robots.txt blocking."""
        mock_check_robots.return_value = False
        
        # We need to prevent actual __init__ since we're testing robots behavior
        with patch('src.phase6.core.crawler.LiveFetcher.__init__', return_value=None):
            fetcher = LiveFetcher()
            # Manually set required attributes
            fetcher.user_agent = "TestAgent"
            fetcher.timeout_s = 30
            fetcher.max_html_bytes = 50000
            fetcher.retry_max = 3
            fetcher.allowed_types = {"text/html"}
            fetcher.requests = Mock()  # Mock as available
            fetcher.session = Mock()
            
            result = fetcher.fetch("https://blocked.com/path")
            
            assert result.success is False
            assert result.status_code == 403
            assert result.fetch_status == FetchStatus.ROBOTS_BLOCKED
            assert result.robots_allowed is False


class TestRobotsCompliance:
    """Test robots.txt handling and caching."""
    
    def setup_method(self):
        """Setup test environment."""
        _robots_cache.clear()
    
    def test_robots_parser_caching(self):
        """Test robots parser is cached per domain."""
        # Clear cache first
        _robots_cache.clear()
        
        # Test that same domain reuses cached parser
        parser1 = get_robots_parser("https://example.com/path1")
        parser2 = get_robots_parser("https://example.com/path2")  # Same domain
        
        # Should be same parser instance for same domain
        assert parser1 is parser2
        
        # Test different domain creates new parser
        parser3 = get_robots_parser("https://different.com/path")
        assert parser3 is not parser1
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "0"})
    def test_robots_check_disabled(self):
        """Test robots checking can be disabled."""
        result = check_robots_allowed("https://example.com/test")
        assert result is True  # Should allow when disabled
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1"})
    def test_robots_check_parser_error(self):
        """Test robots check handles parser errors gracefully."""
        with patch('src.phase6.core.crawler.get_robots_parser', return_value=None):
            result = check_robots_allowed("https://example.com/test")
            assert result is True  # Should default to allowed on error
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1"})
    @patch('src.phase6.core.crawler.get_robots_parser')
    def test_robots_check_allowed(self, mock_get_parser):
        """Test robots check when access is allowed."""
        mock_rp = Mock()
        mock_rp.can_fetch.return_value = True
        mock_get_parser.return_value = mock_rp
        
        result = check_robots_allowed("https://example.com/test", "TestAgent")
        assert result is True
        mock_rp.can_fetch.assert_called_once_with("TestAgent", "https://example.com/test")
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1"})
    @patch('src.phase6.core.crawler.get_robots_parser')
    def test_robots_check_blocked(self, mock_get_parser):
        """Test robots check when access is blocked."""
        mock_rp = Mock()
        mock_rp.can_fetch.return_value = False
        mock_get_parser.return_value = mock_rp
        
        result = check_robots_allowed("https://example.com/blocked", "TestAgent")
        assert result is False
        mock_rp.can_fetch.assert_called_once_with("TestAgent", "https://example.com/blocked")


class TestFetcherFactory:
    """Test fetcher factory function."""
    
    @patch.dict(os.environ, {"CRAWL_MODE": "stub"})
    def test_create_stub_fetcher(self):
        """Test factory creates stub fetcher."""
        fetcher = create_fetcher()
        assert isinstance(fetcher, StubFetcher)
    
    @patch.dict(os.environ, {"CRAWL_MODE": "live"})
    def test_create_live_fetcher(self):
        """Test factory creates live fetcher."""
        fetcher = create_fetcher()
        assert isinstance(fetcher, LiveFetcher)
    
    @patch.dict(os.environ, {"CRAWL_MODE": "unknown"})
    def test_create_fetcher_fallback(self):
        """Test factory falls back to stub for unknown modes."""
        fetcher = create_fetcher()
        assert isinstance(fetcher, StubFetcher)
    
    def test_create_fetcher_default(self):
        """Test factory defaults to stub when CRAWL_MODE not set."""
        # Remove CRAWL_MODE if present
        env = os.environ.copy()
        env.pop("CRAWL_MODE", None)
        
        with patch.dict(os.environ, env, clear=True):
            fetcher = create_fetcher()
            assert isinstance(fetcher, StubFetcher)


class TestFetcherIntegration:
    """Integration tests for fetcher behavior."""
    
    def test_stub_fetcher_url_in_content(self):
        """Test stub fetcher includes URL in generated content."""
        with patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "0"}):
            fetcher = StubFetcher()
            test_url = "https://unique-test-url.com/article/123"
            
            result = fetcher.fetch(test_url)
            
            assert result.success
            content_str = result.content_bytes.decode('utf-8')
            assert test_url in content_str
    
    def test_environment_variable_inheritance(self):
        """Test fetcher properly inherits environment variables."""
        test_env = {
            "CRAWL_MODE": "stub",
            "CRAWL_TIMEOUT_S": "42",
            "MAX_HTML_BYTES": "123456",
            "USER_AGENT": "CustomAgent/2.0",
            "ALLOWED_CONTENT_TYPES": "text/html,text/plain"
        }
        
        with patch.dict(os.environ, test_env):
            fetcher = StubFetcher()
            
            assert fetcher.timeout_s == 42
            assert fetcher.max_html_bytes == 123456
            assert fetcher.user_agent == "CustomAgent/2.0"
            assert "text/html" in fetcher.allowed_types
            assert "text/plain" in fetcher.allowed_types
