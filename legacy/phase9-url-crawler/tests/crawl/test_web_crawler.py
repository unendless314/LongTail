"""
Tests for crawl.web_crawler - timeout, UA header, JS flag, error mapping
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

from src.crawl.web_crawler import WebCrawler
from src.models import CrawlResult
from src.errors import ErrorType
from src.config import Config


class TestWebCrawler:
    """Test cases for WebCrawler"""

    def setup_method(self):
        """Setup test fixtures for each test method."""
        self.config = Config(env_dict={
            'CRAWL_TIMEOUT': '30',
            'CRAWL_USER_AGENT': 'Test-Agent/1.0',
            'CRAWL_JAVASCRIPT': 'true',
            'MAX_CONTENT_LENGTH': '1000000'
        })
    
    def _setup_mock_crawl4ai(self, mock_result):
        """輔助方法：設置 crawl4ai Mock，返回 mock_crawl4ai 和 mock_crawler_instance"""
        from inspect import Signature, Parameter
        
        mock_crawl4ai = Mock()
        mock_crawler_instance = AsyncMock()
        mock_crawler_instance.arun.return_value = mock_result
        
        # 模擬 arun 方法的簽名，支援 url, timeout, extra_headers 參數
        mock_signature = Signature([
            Parameter('url', Parameter.POSITIONAL_OR_KEYWORD),
            Parameter('timeout', Parameter.KEYWORD_ONLY, default=None),
            Parameter('extra_headers', Parameter.KEYWORD_ONLY, default=None)
        ])
        mock_crawler_instance.arun.__signature__ = mock_signature
        
        # 正確設置異步上下文管理器
        async_context_manager = AsyncMock()
        async_context_manager.__aenter__.return_value = mock_crawler_instance
        async_context_manager.__aexit__.return_value = None
        mock_crawl4ai.AsyncWebCrawler.return_value = async_context_manager
        
        return mock_crawl4ai, mock_crawler_instance
    
    @pytest.mark.unit
    def test_initialization_with_defaults(self):
        """Test WebCrawler initialization with default parameters"""
        crawler = WebCrawler(config=self.config)
        
        assert crawler.timeout == 30
        assert crawler.user_agent == 'Test-Agent/1.0'
        assert crawler.javascript_enabled is True
        assert crawler._config == self.config
    
    @pytest.mark.unit
    def test_initialization_with_custom_parameters(self):
        """Test WebCrawler initialization with custom timeout, user_agent, javascript_enabled"""
        crawler = WebCrawler(
            timeout=60,
            user_agent='Custom-Agent/2.0',
            javascript_enabled=False,
            config=self.config
        )
        
        # 明確參數應覆蓋 config 預設值
        assert crawler.timeout == 60
        assert crawler.user_agent == 'Custom-Agent/2.0'
        assert crawler.javascript_enabled is False
    
    @pytest.mark.unit
    def test_parameter_precedence(self):
        """Test parameter precedence: explicit > config > defaults"""
        # None 參數應使用 config 值
        crawler = WebCrawler(
            timeout=None,  # 使用 config
            user_agent='Override-Agent/1.0',  # 明確覆蓋
            javascript_enabled=None,  # 使用 config
            config=self.config
        )
        
        assert crawler.timeout == self.config.CRAWL_TIMEOUT  # 來自 config
        assert crawler.user_agent == 'Override-Agent/1.0'  # 明確參數
        assert crawler.javascript_enabled == self.config.CRAWL_JAVASCRIPT  # 來自 config
    
    @pytest.mark.unit
    def test_crawl_success_with_mock(self):
        """Test successful crawl returns CrawlResult with status='success'"""
        crawler = WebCrawler(config=self.config)
        
        # 設置成功的 Mock 結果
        mock_result = Mock()
        mock_result.success = True
        mock_result.markdown = "# Test Content\nThis is a test."
        
        mock_crawl4ai, _ = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "success"
        assert result.markdown == "# Test Content\nThis is a test."
        assert result.error is None
        assert result.url == "https://example.com"
    
    @pytest.mark.unit
    def test_crawl_empty_content_error(self):
        """Test crawl handles empty content and returns appropriate error"""
        crawler = WebCrawler(config=self.config)
        
        # Mock 返回空內容
        mock_result = Mock()
        mock_result.success = True
        mock_result.markdown = ""  # 空內容
        
        mock_crawl4ai, _ = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.INVALID_CONTENT.value
        assert result.markdown == ""
    
    @pytest.mark.unit
    def test_crawl_content_too_large_error(self):
        """Test crawl handles content too large and returns appropriate error"""
        # 設置較小的內容長度限制用於測試
        config = Config(env_dict={'MAX_CONTENT_LENGTH': '100'})
        crawler = WebCrawler(config=config)
        
        # Mock 返回超長內容
        mock_result = Mock()
        mock_result.success = True
        mock_result.markdown = "a" * 200  # 超過限制的內容
        
        mock_crawl4ai, _ = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.CONTENT_TOO_LARGE.value
        assert result.markdown == ""
    
    @pytest.mark.unit
    def test_crawl_crawl4ai_failure(self):
        """Test crawl handles crawl4ai failure and maps to appropriate error"""
        crawler = WebCrawler(config=self.config)
        
        # Mock crawl4ai 返回失敗
        mock_result = Mock()
        mock_result.success = False
        mock_result.error_message = "404 Not Found"
        
        mock_crawl4ai, _ = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.HTTP_404_ERROR.value
        assert result.markdown == ""
    
    @pytest.mark.unit
    def test_crawl_timeout_error(self):
        """Test crawl handles timeout error and maps to appropriate error type"""
        crawler = WebCrawler(config=self.config)
        
        # 直接在 _import_crawl4ai 中拋出 timeout 異常，避免 asyncio 包裝
        timeout_exception = TimeoutError("Connection timed out")
        
        with patch.object(crawler, '_import_crawl4ai', side_effect=timeout_exception):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.TIMEOUT_ERROR.value
        assert result.markdown == ""
    
    @pytest.mark.unit
    def test_crawl_network_error(self):
        """Test crawl handles network error and maps to appropriate error type"""
        crawler = WebCrawler(config=self.config)
        
        # 直接在 _import_crawl4ai 中拋出網絡異常，避免 asyncio 包裝
        network_exception = ConnectionError("Network unreachable")
        
        with patch.object(crawler, '_import_crawl4ai', side_effect=network_exception):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.NETWORK_ERROR.value
        assert result.markdown == ""
    
    @pytest.mark.unit
    def test_crawl_import_error(self):
        """Test crawl handles crawl4ai import error gracefully"""
        crawler = WebCrawler(config=self.config)
        
        # Mock import 失敗
        import_error = ImportError("crawl4ai not found")
        
        with patch.object(crawler, '_import_crawl4ai', side_effect=import_error):
            result = crawler.crawl("https://example.com")
        
        assert result.status == "failed"
        assert result.error == ErrorType.NETWORK_ERROR.value  # ImportError 被映射為 NETWORK_ERROR
    
    @pytest.mark.unit
    def test_classify_crawl_error(self):
        """Test error classification from crawl4ai error messages"""
        crawler = WebCrawler(config=self.config)
        
        # 測試各種錯誤訊息分類
        assert crawler._classify_crawl_error("Request timeout") == ErrorType.TIMEOUT_ERROR
        assert crawler._classify_crawl_error("404 Not Found") == ErrorType.HTTP_404_ERROR
        assert crawler._classify_crawl_error("403 Forbidden") == ErrorType.HTTP_403_ERROR
        assert crawler._classify_crawl_error("429 Too Many Requests") == ErrorType.HTTP_429_ERROR
        assert crawler._classify_crawl_error("503 Service Unavailable") == ErrorType.HTTP_503_ERROR
        assert crawler._classify_crawl_error("Connection failed") == ErrorType.NETWORK_ERROR
        assert crawler._classify_crawl_error("Unknown error") == ErrorType.PARSE_ERROR
    
    @pytest.mark.unit
    def test_build_crawler_config_javascript_enabled(self):
        """Test crawler config builds correctly with JavaScript enabled"""
        crawler = WebCrawler(javascript_enabled=True, config=self.config)
        config = crawler._build_crawler_config()
        
        assert config['headless'] is True
        assert config['browser_type'] == 'chromium'
    
    @pytest.mark.unit
    def test_build_crawler_config_javascript_disabled(self):
        """Test crawler config builds correctly with JavaScript disabled"""
        crawler = WebCrawler(javascript_enabled=False, config=self.config)
        config = crawler._build_crawler_config()
        
        assert config['headless'] is True
        assert 'browser_type' not in config or config.get('browser_type') != 'chromium'
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_crawl_async_direct(self):
        """Test crawl_async method directly (async test)"""
        crawler = WebCrawler(config=self.config)
        
        # Mock crawl4ai 整個流程
        mock_result = Mock()
        mock_result.success = True
        mock_result.markdown = "# Async Test Content"
        
        mock_crawl4ai, mock_crawler_instance = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = await crawler.crawl_async("https://example.com")
        
        assert result.status == "success"
        assert result.markdown == "# Async Test Content"
        assert result.error is None
        
        # 確認調用了正確的方法（包含新增的 timeout 和 headers 參數）
        mock_crawler_instance.arun.assert_called_once_with(
            url="https://example.com",
            timeout=30,
            extra_headers={'User-Agent': 'Test-Agent/1.0'}
        )
    
    @pytest.mark.unit
    def test_import_crawl4ai_success(self):
        """Test successful crawl4ai import"""
        crawler = WebCrawler(config=self.config)
        
        # Mock 成功導入
        mock_module = Mock()
        with patch('builtins.__import__', return_value=mock_module) as mock_import:
            with patch('importlib.import_module', return_value=mock_module):
                result = crawler._import_crawl4ai()
        
        assert result is not None
    
    @pytest.mark.unit
    def test_import_crawl4ai_failure(self):
        """Test crawl4ai import failure raises appropriate error"""
        crawler = WebCrawler(config=self.config)
        
        # Mock 導入失敗
        with patch('builtins.__import__', side_effect=ImportError("No module named 'crawl4ai'")):
            with pytest.raises(ImportError) as exc_info:
                crawler._import_crawl4ai()
        
        assert "crawl4ai is required" in str(exc_info.value)
    
    @pytest.mark.unit
    def test_validate_content_valid(self):
        """Test content validation with valid content"""
        crawler = WebCrawler(config=self.config)
        
        valid_content = "# Test\nThis is valid content."
        result = crawler._validate_content("https://example.com", valid_content)
        
        assert result is None  # 有效內容應該返回 None
    
    @pytest.mark.unit
    def test_validate_content_empty(self):
        """Test content validation with empty content"""
        crawler = WebCrawler(config=self.config)
        
        result = crawler._validate_content("https://example.com", "")
        
        assert result is not None
        assert result.status == "failed"
        assert result.error == ErrorType.INVALID_CONTENT.value
    
    @pytest.mark.unit
    def test_validate_content_whitespace_only(self):
        """Test content validation with whitespace-only content"""
        crawler = WebCrawler(config=self.config)
        
        result = crawler._validate_content("https://example.com", "   \n\t  ")
        
        assert result is not None
        assert result.status == "failed"
        assert result.error == ErrorType.INVALID_CONTENT.value
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_js_fallback_mechanism(self):
        """Test JavaScript fallback when JS rendering fails"""
        crawler = WebCrawler(javascript_enabled=True, config=self.config)
        
        # Mock JavaScript 相關錯誤
        js_error = Exception("playwright executable not found")
        
        call_count = [0]  # 用於追蹤調用次數
        
        async def mock_perform_crawl(url):
            call_count[0] += 1
            if call_count[0] == 1:
                # 第一次調用拋出 JS 錯誤
                raise js_error
            else:
                # 第二次調用成功
                return CrawlResult(
                    url=url,
                    markdown="# Fallback Success Content",
                    status="success",
                    error=None,
                    timestamp=datetime.now()
                )
        
        # Mock crawl4ai 導入以避免實際導入錯誤
        mock_crawl4ai = Mock()
        
        with patch.object(crawler, '_perform_crawl', side_effect=mock_perform_crawl):
            with patch.object(crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
                result = await crawler.crawl_async("https://js-fallback-test.com")
        
        assert result.status == "success"
        assert result.markdown == "# Fallback Success Content"
        assert call_count[0] == 2  # 確認進行了兩次嘗試
    
    @pytest.mark.unit
    def test_js_error_detection(self):
        """Test JavaScript error detection logic"""
        crawler = WebCrawler(config=self.config)
        
        # 測試各種 JS 相關錯誤
        js_errors = [
            Exception("playwright executable not found"),
            Exception("Chromium browser not found"),
            Exception("timeout waiting for navigation"),
            Exception("browser context error"),
            Exception("websocket connection failed")
        ]
        
        for error in js_errors:
            assert crawler._is_js_related_error(error) is True
        
        # 測試非 JS 錯誤
        non_js_errors = [
            Exception("404 Not Found"),
            Exception("Connection timeout"),
            Exception("Invalid response")
        ]
        
        for error in non_js_errors:
            assert crawler._is_js_related_error(error) is False
    
    @pytest.mark.unit  
    def test_parameter_transmission_to_arun(self):
        """Test that timeout and user-agent are correctly transmitted to arun"""
        custom_crawler = WebCrawler(
            timeout=45, 
            user_agent='Custom-Test-Agent/2.0',
            config=self.config
        )
        
        mock_result = Mock()
        mock_result.success = True
        mock_result.markdown = "# Parameter Test Content"
        
        mock_crawl4ai, mock_crawler_instance = self._setup_mock_crawl4ai(mock_result)
        
        with patch.object(custom_crawler, '_import_crawl4ai', return_value=mock_crawl4ai):
            result = custom_crawler.crawl("https://param-test.com")
        
        # 驗證參數正確傳遞
        mock_crawler_instance.arun.assert_called_once_with(
            url="https://param-test.com",
            timeout=45,
            extra_headers={'User-Agent': 'Custom-Test-Agent/2.0'}
        )
        
        assert result.status == "success"
    
    @pytest.mark.unit
    def test_logging_integration(self, caplog):
        """Test WebCrawler logging integration"""
        import logging
        
        with caplog.at_level(logging.INFO):
            crawler = WebCrawler(config=self.config)
        
        # 檢查初始化日誌
        assert "WebCrawler 初始化完成" in caplog.text
        assert "timeout: 30s" in caplog.text
        assert "JS: True" in caplog.text