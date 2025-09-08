"""
Integration tests for WebCrawler + RetryHandler collaboration.
Tests the complete retry flow with various error scenarios.
"""

import pytest
import time
from unittest.mock import Mock, patch, AsyncMock

from src.crawl.web_crawler import WebCrawler
from src.crawl.retry_handler import RetryHandler
from src.models import CrawlResult
from src.errors import ErrorType
from src.config import Config


class TestCrawlRetryIntegration:
    """Integration tests for WebCrawler and RetryHandler collaboration."""

    def setup_method(self):
        """Setup test fixtures for integration tests."""
        self.config = Config(env_dict={
            'CRAWL_TIMEOUT': '10',
            'CRAWL_USER_AGENT': 'Test-Agent/1.0',
            'CRAWL_JAVASCRIPT': 'false',  # 簡化測試
            'CRAWL_RETRIES': '3',
            'MAX_CONTENT_LENGTH': '1000000'
        })
        
        self.crawler = WebCrawler(config=self.config)
        self.retry_handler = RetryHandler(
            config=self.config,
            base_interval=0.1,  # 快速測試
            max_sleep_cap=1.0,
            jitter_percent=0.05  # 減少抖動避免測試不穩定
        )
    
    def _setup_mock_crawl4ai(self, mock_results):
        """輔助方法：設置 crawl4ai Mock，支持多個結果序列"""
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        if isinstance(mock_results, list):
            mock_crawler_instance.arun.side_effect = mock_results
        else:
            mock_crawler_instance.arun.return_value = mock_results
        
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        return mock_crawl4ai, mock_crawler_instance

    @pytest.mark.integration
    def test_retry_crawl_eventual_success(self):
        """Test retry flow where crawler succeeds after multiple attempts."""
        # 設置複雜的側面效果序列
        failure_result = Mock()
        failure_result.success = False
        failure_result.error_message = "503 Service Unavailable"
        
        success_result = Mock()
        success_result.success = True
        success_result.markdown = "# Integration Test Success"
        
        mock_results = [
            failure_result,  # 第一次失敗
            failure_result,  # 第二次失敗  
            success_result   # 第三次成功
        ]
        
        mock_crawl4ai, mock_crawler_instance = self._setup_mock_crawl4ai(mock_results)
        
        with patch.object(self.crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:  # Mock 睡眠避免延時
                result = self.retry_handler.retry_crawl(
                    self.crawler.crawl, 
                    "https://integration-test.com"
                )
        
        # 驗證最終結果
        assert result.status == "success"
        assert result.markdown == "# Integration Test Success"
        assert result.error is None
        
        # 驗證重試次數
        assert mock_crawler_instance.arun.call_count == 3
        assert mock_sleep.call_count == 2  # 兩次重試間隔

    @pytest.mark.integration
    def test_retry_crawl_permanent_failure(self):
        """Test retry flow where all attempts fail with retryable errors."""
        # Mock crawl4ai 所有嘗試都失敗
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        failure_result = Mock()
        failure_result.success = False
        failure_result.error_message = "Request timeout"
        
        mock_crawler_instance.arun.return_value = failure_result
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        with patch.object(self.crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:
                result = self.retry_handler.retry_crawl(
                    self.crawler.crawl,
                    "https://failing-site.com"
                )
        
        # 驗證最終結果是失敗
        assert result.status == "failed"
        assert result.error == ErrorType.TIMEOUT_ERROR.value
        
        # 驗證用盡所有重試次數
        assert mock_crawler_instance.arun.call_count == 3
        assert mock_sleep.call_count == 2

    @pytest.mark.integration
    def test_retry_crawl_non_retryable_immediate_failure(self):
        """Test retry flow immediately fails for non-retryable errors."""
        # Mock crawl4ai 返回 404 錯誤（不可重試）
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        not_found_result = Mock()
        not_found_result.success = False
        not_found_result.error_message = "404 Not Found"
        
        mock_crawler_instance.arun.return_value = not_found_result
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        with patch.object(self.crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:
                result = self.retry_handler.retry_crawl(
                    self.crawler.crawl,
                    "https://not-found.com"
                )
        
        # 驗證立即失敗，不進行重試
        assert result.status == "failed"
        assert result.error == ErrorType.HTTP_404_ERROR.value
        assert mock_crawler_instance.arun.call_count == 1
        assert mock_sleep.call_count == 0

    @pytest.mark.integration
    def test_retry_crawl_mixed_error_scenarios(self):
        """Test retry flow with mixed error types during attempts."""
        # Mock crawl4ai 返回不同類型錯誤的序列
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        timeout_result = Mock()
        timeout_result.success = False
        timeout_result.error_message = "Request timeout"
        
        service_unavailable_result = Mock()
        service_unavailable_result.success = False
        service_unavailable_result.error_message = "503 Service Unavailable"
        
        success_result = Mock()
        success_result.success = True
        success_result.markdown = "# Mixed Errors Success"
        
        mock_crawler_instance.arun.side_effect = [
            timeout_result,              # 第一次：超時錯誤（可重試）
            service_unavailable_result,  # 第二次：服務不可用（可重試）
            success_result              # 第三次：成功
        ]
        
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        with patch.object(self.crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:
                result = self.retry_handler.retry_crawl(
                    self.crawler.crawl,
                    "https://mixed-errors.com"
                )
        
        assert result.status == "success"
        assert result.markdown == "# Mixed Errors Success"
        assert mock_crawler_instance.arun.call_count == 3
        assert mock_sleep.call_count == 2

    @pytest.mark.integration
    def test_retry_crawl_exception_raised_flow(self):
        """Test retry flow when crawler raises exceptions instead of returning results."""
        # 設置爬蟲拋出異常而不是返回結果
        def mock_crawl_with_exceptions(url):
            if hasattr(mock_crawl_with_exceptions, 'call_count'):
                mock_crawl_with_exceptions.call_count += 1
            else:
                mock_crawl_with_exceptions.call_count = 1
            
            if mock_crawl_with_exceptions.call_count <= 2:
                raise TimeoutError("Connection timed out")  # 可重試異常
            else:
                return CrawlResult(
                    url=url,
                    markdown="# Exception Recovery Success",
                    status="success"
                )
        
        with patch('time.sleep') as mock_sleep:
            result = self.retry_handler.retry_crawl(
                mock_crawl_with_exceptions,
                "https://exception-test.com"
            )
        
        assert result.status == "success"
        assert result.markdown == "# Exception Recovery Success"
        assert mock_sleep.call_count == 2

    @pytest.mark.integration
    def test_retry_crawl_content_validation_integration(self):
        """Test retry flow with content validation failures."""
        # Mock crawl4ai 前兩次返回無效內容，第三次返回有效內容
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        empty_content_result = Mock()
        empty_content_result.success = True
        empty_content_result.markdown = ""  # 空內容會被驗證失敗
        
        valid_content_result = Mock()
        valid_content_result.success = True
        valid_content_result.markdown = "# Valid Content After Validation"
        
        mock_crawler_instance.arun.side_effect = [
            empty_content_result,   # 第一次：空內容
            empty_content_result,   # 第二次：空內容  
            valid_content_result    # 第三次：有效內容
        ]
        
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        with patch.object(self.crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:
                result = self.retry_handler.retry_crawl(
                    self.crawler.crawl,
                    "https://content-validation.com"
                )
        
        # 驗證內容驗證失敗不會重試（因為 INVALID_CONTENT 是不可重試錯誤）
        assert result.status == "failed"
        assert result.error == ErrorType.INVALID_CONTENT.value
        assert mock_crawler_instance.arun.call_count == 1  # 第一次失敗就停止了
        assert mock_sleep.call_count == 0

    @pytest.mark.integration
    def test_backoff_timing_in_real_retry_flow(self, monkeypatch):
        """Test exponential backoff timing in actual retry flow."""
        sleep_calls = []
        
        def mock_sleep(seconds):
            sleep_calls.append(seconds)
        
        monkeypatch.setattr(time, 'sleep', mock_sleep)
        
        # 設置總是失敗的爬取函數
        def always_timeout_crawl(url):
            return CrawlResult(
                url=url,
                markdown="",
                status="failed",
                error=ErrorType.TIMEOUT_ERROR.value
            )
        
        result = self.retry_handler.retry_crawl(
            always_timeout_crawl,
            "https://backoff-test.com",
            max_attempts=4  # 4 次嘗試，3 次睡眠
        )
        
        # 驗證睡眠次數和指數增長
        assert len(sleep_calls) == 3  # max_attempts - 1
        assert all(sleep_time > 0 for sleep_time in sleep_calls)
        
        # 驗證指數增長趨勢（考慮抖動影響）
        # 基礎間隔 0.1，應該是 0.1, 0.2, 0.4 左右（±5% 抖動）
        assert 0.05 <= sleep_calls[0] <= 0.15
        assert 0.15 <= sleep_calls[1] <= 0.25  
        assert 0.35 <= sleep_calls[2] <= 0.45

    @pytest.mark.integration
    def test_full_dependency_injection_flow(self):
        """Test complete flow with dependency injection and custom config."""
        # 創建自定義配置
        custom_config = Config(env_dict={
            'CRAWL_RETRIES': '2',  # 只重試 2 次
            'CRAWL_TIMEOUT': '5',
            'MAX_CONTENT_LENGTH': '500'  # 較小的限制
        })
        
        # 使用依賴注入創建組件
        custom_crawler = WebCrawler(
            timeout=15,  # 覆蓋 config 設置
            javascript_enabled=False,
            config=custom_config
        )
        
        custom_retry_handler = RetryHandler(
            config=custom_config,
            base_interval=0.05,  # 更快的測試
        )
        
        # Mock 失敗場景
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        
        failure_result = Mock()
        failure_result.success = False  
        failure_result.error_message = "Network error"
        
        mock_crawler_instance.arun.return_value = failure_result
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        with patch.object(custom_crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            with patch('time.sleep') as mock_sleep:
                result = custom_retry_handler.retry_crawl(
                    custom_crawler.crawl,
                    "https://di-test.com"
                )
        
        # 驗證自定義配置生效
        assert custom_crawler.timeout == 15  # 明確參數覆蓋 config
        assert mock_crawler_instance.arun.call_count == 2  # CRAWL_RETRIES=2
        assert mock_sleep.call_count == 1  # 2 次嘗試之間 1 次睡眠
        
        assert result.status == "failed"
        assert result.error == ErrorType.NETWORK_ERROR.value

    @pytest.mark.integration
    def test_logging_in_integration_flow(self, caplog):
        """Test logging throughout the complete retry flow."""
        import logging
        
        with caplog.at_level(logging.INFO):
            # 設置簡單的成功場景以檢查日誌
            def simple_success_crawl(url):
                return CrawlResult(
                    url=url,
                    markdown="# Logging Test Content",
                    status="success"
                )
            
            result = self.retry_handler.retry_crawl(
                simple_success_crawl,
                "https://logging-test.com"
            )
        
        # 驗證關鍵日誌出現
        assert "開始重試爬取" in caplog.text
        assert "logging-test.com" in caplog.text
        assert "爬取成功" in caplog.text
        assert "嘗試次數：1" in caplog.text
        
        assert result.status == "success"