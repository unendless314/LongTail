"""
Tests for crawl.retry_handler - retry strategy, error classification, backoff
"""

import pytest
import time
from datetime import datetime
from unittest.mock import Mock, patch

from src.crawl.retry_handler import RetryHandler
from src.models import CrawlResult
from src.errors import ErrorType
from src.config import Config


class TestRetryHandler:
    """Test cases for RetryHandler"""

    def setup_method(self):
        """Setup test fixtures for each test method."""
        self.config = Config(env_dict={
            'CRAWL_RETRIES': '3',
            'RETRY_INTERVAL': '2'
        })
        self.handler = RetryHandler(
            config=self.config,
            base_interval=1.0,  # 測試時使用較短間隔
            max_sleep_cap=5.0,
            jitter_percent=0.1
        )
    
    @pytest.mark.unit
    def test_should_retry_timeout_error(self):
        """Test should_retry returns True for timeout errors"""
        # 測試各種 timeout 錯誤格式
        assert self.handler.should_retry(ErrorType.TIMEOUT_ERROR) is True
        assert self.handler.should_retry("timeout_error") is True
        assert self.handler.should_retry(TimeoutError("Connection timed out")) is True
    
    @pytest.mark.unit
    def test_should_retry_503_error(self):
        """Test should_retry returns True for 503 service unavailable"""
        assert self.handler.should_retry(ErrorType.HTTP_503_ERROR) is True
        assert self.handler.should_retry("http_503_error") is True
        
        # 測試帶有 503 訊息的一般異常
        mock_exception = Exception("503 Service Unavailable")
        assert self.handler.should_retry(mock_exception) is True
    
    @pytest.mark.unit
    def test_should_retry_429_error(self):
        """Test should_retry returns True for 429 rate limiting"""
        assert self.handler.should_retry(ErrorType.HTTP_429_ERROR) is True
        assert self.handler.should_retry("http_429_error") is True
        
        mock_exception = Exception("429 Too Many Requests")
        assert self.handler.should_retry(mock_exception) is True
    
    @pytest.mark.unit
    def test_should_retry_404_error(self):
        """Test should_retry returns False for 404 not found"""
        assert self.handler.should_retry(ErrorType.HTTP_404_ERROR) is False
        assert self.handler.should_retry("http_404_error") is False
        
        mock_exception = Exception("404 Not Found")
        assert self.handler.should_retry(mock_exception) is False
    
    @pytest.mark.unit
    def test_should_retry_403_error(self):
        """Test should_retry returns False for 403 forbidden"""
        assert self.handler.should_retry(ErrorType.HTTP_403_ERROR) is False
        assert self.handler.should_retry("http_403_error") is False
        
        mock_exception = Exception("403 Forbidden")
        assert self.handler.should_retry(mock_exception) is False
    
    @pytest.mark.unit
    def test_should_retry_unknown_error(self):
        """Test should_retry returns False for unknown error strings"""
        assert self.handler.should_retry("unknown_error_type") is False
        assert self.handler.should_retry(42) is False  # 不支援的類型
    
    @pytest.mark.unit
    def test_retry_crawl_immediate_success(self):
        """Test retry_crawl returns immediately on first success"""
        mock_crawl_func = Mock()
        success_result = CrawlResult(
            url="https://example.com",
            markdown="# Test Content",
            status="success"
        )
        mock_crawl_func.return_value = success_result
        
        with patch('time.sleep') as mock_sleep:
            result = self.handler.retry_crawl(mock_crawl_func, "https://example.com")
        
        assert result == success_result
        assert mock_crawl_func.call_count == 1
        assert mock_sleep.call_count == 0  # 成功時不需要重試
    
    @pytest.mark.unit  
    def test_retry_crawl_success_after_retries(self):
        """Test retry_crawl succeeds after retries for retryable errors"""
        mock_crawl_func = Mock()
        
        # 前兩次返回失敗，第三次成功
        timeout_result = CrawlResult(
            url="https://example.com",
            markdown="",
            status="failed",
            error=ErrorType.TIMEOUT_ERROR.value
        )
        success_result = CrawlResult(
            url="https://example.com", 
            markdown="# Success Content",
            status="success"
        )
        mock_crawl_func.side_effect = [timeout_result, timeout_result, success_result]
        
        with patch('time.sleep') as mock_sleep:
            result = self.handler.retry_crawl(mock_crawl_func, "https://example.com")
        
        assert result == success_result
        assert mock_crawl_func.call_count == 3
        assert mock_sleep.call_count == 2  # 兩次重試間隔
    
    @pytest.mark.unit
    def test_retry_crawl_max_attempts_reached(self):
        """Test retry_crawl fails after reaching max attempts"""
        mock_crawl_func = Mock()
        
        # 所有嘗試都返回重試錯誤
        timeout_result = CrawlResult(
            url="https://example.com",
            markdown="",
            status="failed", 
            error=ErrorType.TIMEOUT_ERROR.value
        )
        mock_crawl_func.return_value = timeout_result
        
        with patch('time.sleep') as mock_sleep:
            result = self.handler.retry_crawl(
                mock_crawl_func, 
                "https://example.com",
                max_attempts=3
            )
        
        assert result == timeout_result
        assert mock_crawl_func.call_count == 3
        assert mock_sleep.call_count == 2  # max_attempts-1 次間隔
    
    @pytest.mark.unit
    def test_retry_crawl_non_retryable_error_in_result(self):
        """Test retry_crawl fails immediately for non-retryable errors in result"""
        mock_crawl_func = Mock()
        
        # 返回不可重試錯誤
        not_found_result = CrawlResult(
            url="https://example.com",
            markdown="",
            status="failed",
            error=ErrorType.HTTP_404_ERROR.value
        )
        mock_crawl_func.return_value = not_found_result
        
        with patch('time.sleep') as mock_sleep:
            result = self.handler.retry_crawl(mock_crawl_func, "https://example.com")
        
        assert result == not_found_result
        assert mock_crawl_func.call_count == 1
        assert mock_sleep.call_count == 0  # 不可重試錯誤不進行重試
    
    @pytest.mark.unit
    def test_retry_crawl_non_retryable_exception_raised(self):
        """Test retry_crawl fails immediately for non-retryable exceptions"""
        mock_crawl_func = Mock()
        
        # 拋出不可重試異常
        not_found_exception = Exception("404 Not Found")
        mock_crawl_func.side_effect = not_found_exception
        
        with patch('time.sleep') as mock_sleep:
            with pytest.raises(Exception) as exc_info:
                self.handler.retry_crawl(mock_crawl_func, "https://example.com")
        
        assert exc_info.value == not_found_exception
        assert mock_crawl_func.call_count == 1
        assert mock_sleep.call_count == 0  # 不可重試異常立即拋出
    
    @pytest.mark.unit
    def test_retry_crawl_retryable_exception_exhausted(self):
        """Test retry_crawl raises exception after exhausting retries"""
        mock_crawl_func = Mock()
        
        # 所有嘗試都拋出可重試異常
        timeout_exception = TimeoutError("Request timed out")
        mock_crawl_func.side_effect = timeout_exception
        
        with patch('time.sleep') as mock_sleep:
            with pytest.raises(TimeoutError) as exc_info:
                self.handler.retry_crawl(
                    mock_crawl_func,
                    "https://example.com", 
                    max_attempts=2
                )
        
        assert exc_info.value == timeout_exception
        assert mock_crawl_func.call_count == 2
        assert mock_sleep.call_count == 1  # max_attempts-1 次間隔
    
    @pytest.mark.unit
    def test_backoff_calculation(self):
        """Test exponential backoff calculation with jitter"""
        # 測試指數退避公式：base * 2^(attempt-1)
        sleep_time_1 = self.handler._calculate_backoff_sleep(1)
        sleep_time_2 = self.handler._calculate_backoff_sleep(2)
        sleep_time_3 = self.handler._calculate_backoff_sleep(3)
        
        # 檢查指數增長趨勢（考慮抖動範圍）
        base = self.handler._base_interval
        assert 0.1 <= sleep_time_1 <= base * 1.2  # base=1, 考慮±10%抖動
        assert base * 1.8 <= sleep_time_2 <= base * 2.2  # base*2=2, 考慮±10%抖動
        assert base * 3.6 <= sleep_time_3 <= base * 4.4  # base*4=4, 考慮±10%抖動
        
        # 測試最大睡眠時間上限
        large_attempt_sleep = self.handler._calculate_backoff_sleep(10)
        assert large_attempt_sleep <= self.handler._max_sleep_cap + 0.5  # 考慮抖動
    
    @pytest.mark.unit
    def test_config_integration(self):
        """Test RetryHandler integrates with Config properly"""
        test_config = Config(env_dict={
            'CRAWL_RETRIES': '5',
            'RETRY_INTERVAL': '3'  # 此參數實際不使用，但要確保不影響
        })
        handler = RetryHandler(config=test_config)
        
        mock_crawl_func = Mock()
        timeout_result = CrawlResult(
            url="https://example.com",
            markdown="",
            status="failed",
            error=ErrorType.TIMEOUT_ERROR.value
        )
        mock_crawl_func.return_value = timeout_result
        
        with patch('time.sleep'):
            handler.retry_crawl(mock_crawl_func, "https://example.com")
        
        # 應該嘗試 5 次（來自 CRAWL_RETRIES）
        assert mock_crawl_func.call_count == 5
    
    @pytest.mark.unit
    def test_sleep_monkeypatch_integration(self, monkeypatch):
        """Test retry_crawl properly uses time.sleep (for monkeypatch testing)"""
        sleep_calls = []
        
        def mock_sleep(seconds):
            sleep_calls.append(seconds)
        
        monkeypatch.setattr(time, 'sleep', mock_sleep)
        
        mock_crawl_func = Mock()
        timeout_result = CrawlResult(
            url="https://example.com",
            markdown="", 
            status="failed",
            error=ErrorType.TIMEOUT_ERROR.value
        )
        mock_crawl_func.return_value = timeout_result
        
        self.handler.retry_crawl(
            mock_crawl_func,
            "https://example.com",
            max_attempts=3
        )
        
        # 應該有 2 次睡眠（3次嘗試之間）
        assert len(sleep_calls) == 2
        # 檢查睡眠時間符合指數退避規律
        assert all(sleep_time > 0 for sleep_time in sleep_calls)
        assert sleep_calls[1] > sleep_calls[0]  # 第二次睡眠應該更長