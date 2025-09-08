"""
Tests for crawl.retry_handler - retry strategy, error classification, backoff
"""

import pytest


class TestRetryHandler:
    """Test cases for RetryHandler"""
    
    @pytest.mark.unit
    def test_should_retry_timeout_error(self):
        """Test should_retry returns True for timeout errors"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_should_retry_503_error(self):
        """Test should_retry returns True for 503 service unavailable"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_should_retry_404_error(self):
        """Test should_retry returns False for 404 not found"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_should_retry_403_error(self):
        """Test should_retry returns False for 403 forbidden"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_retry_crawl_success_after_retries(self):
        """Test retry_crawl succeeds after retries for retryable errors"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_retry_crawl_max_attempts_reached(self):
        """Test retry_crawl fails after reaching max attempts"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_retry_crawl_non_retryable_error(self):
        """Test retry_crawl fails immediately for non-retryable errors"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_retry_interval_respected(self):
        """Test retry_crawl respects retry interval (use monkeypatch to mock sleep)"""
        pytest.fail("待實作（重要功能）")