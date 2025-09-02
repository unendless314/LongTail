"""
Unit tests for critical crawler fixes.

Tests robots allowlist, 429 handling, and exception classification.
"""

import os
import pytest
from unittest.mock import Mock, patch, mock_open
from src.phase6.core.robots import check_robots_allowed, _url_matches_allowlist, _load_robots_allowlist
from src.phase6.core.fetchers.live import LiveFetcher
from src.phase6.core.contracts import FetchStatus


class TestRobotsAllowlist:
    """Test robots.txt allowlist override functionality."""
    
    @pytest.fixture(autouse=True)
    def reset_cache(self):
        """Reset robots cache before each test."""
        # Clear global caches
        from src.phase6.core import robots
        robots._robots_allowlist = None
        robots._robots_cache.clear()
        yield
        robots._robots_allowlist = None
        robots._robots_cache.clear()
    
    def test_allowlist_exact_domain_match(self):
        """Test exact domain matching in allowlist."""
        allowlist = {"example.com", "test.org"}
        
        assert _url_matches_allowlist("https://example.com/path", allowlist) is True
        assert _url_matches_allowlist("http://example.com", allowlist) is True
        assert _url_matches_allowlist("https://other.com", allowlist) is False
    
    def test_allowlist_wildcard_subdomain_match(self):
        """Test wildcard subdomain matching."""
        allowlist = {"*.example.com"}
        
        assert _url_matches_allowlist("https://api.example.com", allowlist) is True
        assert _url_matches_allowlist("https://sub.api.example.com", allowlist) is True
        assert _url_matches_allowlist("https://example.com", allowlist) is True
        assert _url_matches_allowlist("https://other.com", allowlist) is False
    
    def test_allowlist_path_pattern_match(self):
        """Test path pattern matching."""
        allowlist = {"example.com/api/*", "test.org/public"}
        
        assert _url_matches_allowlist("https://example.com/api/v1", allowlist) is True
        assert _url_matches_allowlist("https://example.com/api/v1/users", allowlist) is True
        assert _url_matches_allowlist("https://test.org/public", allowlist) is True
        assert _url_matches_allowlist("https://example.com/other", allowlist) is False
        assert _url_matches_allowlist("https://test.org/private", allowlist) is False
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1", "ROBOTS_OVERRIDE_ENABLED": "true"})
    @patch("src.phase6.core.robots.Path")
    def test_robots_allowlist_override(self, mock_path):
        """Test that allowlist override bypasses robots.txt."""
        # Mock allowlist file
        mock_file = mock_open(read_data="example.com\n*.test.org\n# comment\n")
        mock_path.return_value.exists.return_value = True
        mock_path.return_value.open.return_value = mock_file.return_value
        
        # Mock robots parser that blocks everything
        with patch("src.phase6.core.robots.get_robots_parser") as mock_parser:
            parser_mock = Mock()
            parser_mock.can_fetch.return_value = False
            mock_parser.return_value = parser_mock
            
            # Should be allowed due to allowlist override
            result = check_robots_allowed("https://example.com/path")
            assert result is True
            
            # Should be blocked (not in allowlist)
            result = check_robots_allowed("https://blocked.com/path")
            assert result is False
    
    @patch.dict(os.environ, {"RESPECT_ROBOTS_TXT": "1", "ROBOTS_OVERRIDE_ENABLED": "false"})
    def test_robots_override_disabled(self):
        """Test that override is disabled when ROBOTS_OVERRIDE_ENABLED=false."""
        with patch("src.phase6.core.robots.get_robots_parser") as mock_parser:
            parser_mock = Mock()
            parser_mock.can_fetch.return_value = False
            mock_parser.return_value = parser_mock
            
            # Should be blocked even if domain would match allowlist
            result = check_robots_allowed("https://example.com/path")
            assert result is False


class TestHTTP429Handling:
    """Test HTTP 429 and Retry-After header handling."""
    
    def test_429_with_retry_after_seconds(self):
        """Test 429 handling with Retry-After in seconds."""
        fetcher = LiveFetcher()
        
        if not fetcher.session:
            pytest.skip("requests not available")
        
        # Mock response with 429 and Retry-After
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.headers = {'Retry-After': '30'}
        mock_response.url = "http://example.com"
        
        with patch.object(fetcher.session, 'get') as mock_get:
            with patch('time.sleep') as mock_sleep:
                # First call returns 429, second call returns 200
                success_response = Mock()
                success_response.status_code = 200
                success_response.headers = {'content-type': 'text/html'}
                success_response.iter_content.return_value = [b'<html>test</html>']
                success_response.url = "http://example.com"
                
                mock_get.side_effect = [mock_response, success_response]
                
                result = fetcher.fetch("http://example.com")
                
                # Should have slept for the Retry-After duration
                mock_sleep.assert_called_with(30)
                assert result.success is True
    
    def test_429_retry_after_capped(self):
        """Test that Retry-After is capped to maximum value."""
        fetcher = LiveFetcher()
        
        if not fetcher.session:
            pytest.skip("requests not available")
        
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.headers = {'Retry-After': '600'}  # 10 minutes
        mock_response.url = "http://example.com"
        
        with patch.object(fetcher.session, 'get') as mock_get:
            with patch('time.sleep') as mock_sleep:
                success_response = Mock()
                success_response.status_code = 200
                success_response.headers = {'content-type': 'text/html'}
                success_response.iter_content.return_value = [b'<html>test</html>']
                success_response.url = "http://example.com"
                
                mock_get.side_effect = [mock_response, success_response]
                
                result = fetcher.fetch("http://example.com")
                
                # Should be capped to 300 seconds (5 minutes)
                mock_sleep.assert_called_with(300)


class TestExceptionHandling:
    """Test proper exception classification in LiveFetcher."""
    
    def test_timeout_exception_handling(self):
        """Test that requests.Timeout is properly caught."""
        fetcher = LiveFetcher()
        
        if not fetcher.session:
            pytest.skip("requests not available")
        
        with patch.object(fetcher.session, 'get') as mock_get:
            mock_get.side_effect = fetcher.requests.exceptions.Timeout("Connection timeout")
            
            result = fetcher.fetch("http://example.com")
            
            assert result.success is False
            assert result.fetch_status == FetchStatus.TIMEOUT
            assert "timeout" in result.error_message.lower()
    
    def test_request_exception_handling(self):
        """Test that requests.RequestException is properly caught."""
        fetcher = LiveFetcher()
        
        if not fetcher.session:
            pytest.skip("requests not available")
        
        with patch.object(fetcher.session, 'get') as mock_get:
            mock_get.side_effect = fetcher.requests.exceptions.ConnectionError("Network error")
            
            result = fetcher.fetch("http://example.com")
            
            assert result.success is False
            assert result.fetch_status == FetchStatus.NETWORK_ERROR
            assert "Network error" in result.error_message