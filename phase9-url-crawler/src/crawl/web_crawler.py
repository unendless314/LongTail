"""WebCrawler - 基於 Crawl4AI 的異步網頁爬取器"""

import asyncio
import logging
import inspect
from datetime import datetime
from typing import Optional, Dict, Any

from src.config import Config
from src.models import CrawlResult
from src.errors import ErrorType, map_exception_to_error_type


class WebCrawler:
    """
    基於 Crawl4AI AsyncWebCrawler 的網頁爬取器。
    
    支持 JavaScript 渲染、內容長度限制和錯誤處理。
    使用延遲 import 策略便於單元測試。
    """
    
    def __init__(self, 
                 timeout: Optional[int] = None, 
                 user_agent: Optional[str] = None,
                 javascript_enabled: Optional[bool] = None,
                 config: Optional[Config] = None):
        """
        初始化爬取器配置。
        
        參數優先序：明確參數 > config > 預設值
        
        Args:
            timeout: 超時時間，None 時使用 config 或環境變數（預設 30 秒）
            user_agent: User Agent，None 時使用 config 或環境變數
            javascript_enabled: 是否啟用 JavaScript 渲染，None 時使用 config 或環境變數（預設 True）
            config: 配置實例，None 時創建新實例
        """
        self._config = config or Config()
        self._logger = logging.getLogger('phase9.crawl.web_crawler')
        
        # 參數優先序：明確參數 > config > 預設值
        self.timeout = timeout if timeout is not None else self._config.CRAWL_TIMEOUT
        self.user_agent = user_agent if user_agent is not None else self._config.CRAWL_USER_AGENT  
        self.javascript_enabled = (javascript_enabled 
                                  if javascript_enabled is not None 
                                  else self._config.CRAWL_JAVASCRIPT)
        
        self._crawl4ai_module = None  # 延遲導入
        self._js_unsupported = False  # JS 不支援緩存標記，避免重複降級嘗試
        self._logger.info(f"WebCrawler 初始化完成 - timeout: {self.timeout}s, JS: {self.javascript_enabled}")
        
    def crawl(self, url: str) -> CrawlResult:
        """
        爬取單個 URL，返回 Markdown 格式內容。
        
        此方法是 crawl_async 的同步包裝器，適合在同步環境中調用。
        
        注意：如果已在異步環境中（如 Jupyter notebook 或其他異步函數），
        請直接使用 crawl_async() 方法避免事件循環衝突。
        
        Args:
            url: 目標 URL
            
        Returns:
            CrawlResult: 包含 Markdown 內容、狀態和錯誤信息
            
        Examples:
            >>> crawler = WebCrawler()
            >>> result = crawler.crawl("https://example.com")
            >>> if result.status == 'success':
            ...     print(result.markdown)
            
        Raises:
            RuntimeError: 如果在已運行的事件循環中調用
        """
        try:
            # 檢查是否已在運行的事件循環中
            try:
                loop = asyncio.get_running_loop()
                if loop and loop.is_running():
                    error_msg = (
                        "無法在已運行的事件循環中使用 crawl()。"
                        "請在異步環境中改用 await crawl_async() 方法。"
                    )
                    self._logger.error(f"事件循環衝突：{url}，{error_msg}")
                    return CrawlResult(
                        url=url,
                        markdown="",
                        status="failed",
                        error=ErrorType.CONFIG_ERROR.value,
                        timestamp=datetime.now()
                    )
            except RuntimeError:
                # 沒有運行的事件循環，可以安全使用 asyncio.run()
                pass
            
            # 在同步環境中運行異步爬取
            return asyncio.run(self.crawl_async(url))
            
        except RuntimeError as e:
            if "cannot be called from a running event loop" in str(e):
                error_msg = (
                    "無法在已運行的事件循環中使用 crawl()。"
                    "請在異步環境中改用 await crawl_async() 方法。"
                )
                self._logger.error(f"事件循環衝突：{url}，{error_msg}")
                return CrawlResult(
                    url=url,
                    markdown="",
                    status="failed",
                    error=ErrorType.CONFIG_ERROR.value,
                    timestamp=datetime.now()
                )
            else:
                raise
        except Exception as e:
            self._logger.error(f"同步爬取失敗：{url}，異常：{e}")
            error_type = map_exception_to_error_type(e)
            return CrawlResult(
                url=url,
                markdown="",
                status="failed", 
                error=error_type.value,
                timestamp=datetime.now()
            )
    
    async def crawl_async(self, url: str) -> CrawlResult:
        """
        異步爬取單個 URL，返回 Markdown 格式內容。
        
        這是核心爬取方法，使用 Crawl4AI AsyncWebCrawler 進行爬取。
        支持自動 JavaScript 降級機制。
        
        Args:
            url: 目標 URL
            
        Returns:
            CrawlResult: 包含 Markdown 內容、狀態和錯誤信息
        """
        self._logger.info(f"開始爬取：{url}")
        
        # 延遲導入 crawl4ai，便於測試時 mock
        if self._crawl4ai_module is None:
            self._crawl4ai_module = self._import_crawl4ai()
        
        return await self._attempt_crawl_with_fallback(url)
    
    async def _attempt_crawl_with_fallback(self, url: str) -> CrawlResult:
        """
        嘗試爬取，支持 JavaScript 降級回退機制。
        
        使用緩存機制避免重複的 JS 降級嘗試。
        
        Args:
            url: 目標 URL
            
        Returns:
            CrawlResult: 爬取結果
        """
        # 如果已知 JS 不支援，直接使用非 JS 模式
        if self._js_unsupported and self.javascript_enabled:
            self._logger.debug(f"使用緩存的 JS 降級配置爬取：{url}")
            original_js_enabled = self.javascript_enabled
            try:
                self.javascript_enabled = False
                return await self._perform_crawl(url)
            finally:
                self.javascript_enabled = original_js_enabled
        
        try:
            # 第一次嘗試：使用當前配置
            return await self._perform_crawl(url)
            
        except Exception as e:
            # 檢查是否為 JavaScript 相關錯誤且當前啟用了 JS
            if self.javascript_enabled and self._is_js_related_error(e):
                self._logger.warning(f"JavaScript 爬取失敗，嘗試降級至非 JS 模式：{url}，錯誤：{e}")
                
                # 標記 JS 不支援，避免後續重複嘗試
                self._js_unsupported = True
                
                # 暫時禁用 JavaScript 並重試一次
                original_js_enabled = self.javascript_enabled
                try:
                    self.javascript_enabled = False
                    result = await self._perform_crawl(url)
                    self._logger.info(f"JS 降級成功，將緩存此配置用於後續爬取")
                    return result
                finally:
                    # 恢復原始設置
                    self.javascript_enabled = original_js_enabled
            else:
                # 非 JS 錯誤或已經是非 JS 模式，直接返回失敗結果
                self._logger.error(f"爬取異常：{url}，異常：{e}")
                error_type = map_exception_to_error_type(e)
                return CrawlResult(
                    url=url,
                    markdown="",
                    status="failed",
                    error=error_type.value,
                    timestamp=datetime.now()
                )
    
    async def _perform_crawl(self, url: str) -> CrawlResult:
        """
        執行實際的爬取操作。
        
        Args:
            url: 目標 URL
            
        Returns:
            CrawlResult: 爬取結果
        """
        crawler_config = self._build_crawler_config()
        
        async with self._crawl4ai_module.AsyncWebCrawler(**crawler_config) as crawler:
            # 安全地調用 arun，避免不支援的參數導致運行時錯誤
            result = await self._safe_arun_call(crawler, url)
            
            # 檢查爬取是否成功
            if not result.success:
                error_msg = getattr(result, 'error_message', 'Unknown crawl error')
                self._logger.warning(f"爬取失敗：{url}，錯誤：{error_msg}")
                
                # 嘗試從錯誤訊息推斷錯誤類型
                error_type = self._classify_crawl_error(error_msg)
                return CrawlResult(
                    url=url,
                    markdown="",
                    status="failed",
                    error=error_type.value,
                    timestamp=datetime.now()
                )
            
            # 獲取 Markdown 內容
            markdown_content = getattr(result, 'markdown', '')
            
            # 驗證內容
            validation_result = self._validate_content(url, markdown_content)
            if validation_result:
                return validation_result
            
            self._logger.info(f"爬取成功：{url}，內容長度：{len(markdown_content)} 字元，JS模式：{self.javascript_enabled}")
            return CrawlResult(
                url=url,
                markdown=markdown_content,
                status="success",
                error=None,
                timestamp=datetime.now()
            )
    
    async def _safe_arun_call(self, crawler, url: str):
        """
        安全地調用 crawler.arun，處理不支援的參數。
        
        先嘗試使用完整參數，失敗時回退到基本調用。
        
        Args:
            crawler: AsyncWebCrawler 實例
            url: 目標 URL
            
        Returns:
            爬取結果
        """
        # 先嘗試檢查 arun 簽名以確定支援的參數
        try:
            supported_params = self._get_supported_arun_params(crawler)
            arun_params = self._build_arun_params(url, supported_params)
            self._logger.debug(f"使用參數調用 arun：{list(arun_params.keys())}")
            return await crawler.arun(**arun_params)
        except (TypeError, AttributeError) as e:
            # 如果參數檢查或調用失敗，回退到基本調用
            self._logger.warning(f"完整參數調用失敗，回退到基本調用：{e}")
            return await crawler.arun(url=url)
    
    def _get_supported_arun_params(self, crawler) -> set:
        """
        檢查 arun 方法支援的參數。
        
        Args:
            crawler: AsyncWebCrawler 實例
            
        Returns:
            支援的參數名稱集合
        """
        try:
            sig = inspect.signature(crawler.arun)
            return set(sig.parameters.keys())
        except (AttributeError, ValueError):
            # 如果無法獲取簽名，返回基本參數
            return {'url'}
    
    def _build_arun_params(self, url: str, supported_params: set) -> Dict[str, Any]:
        """
        根據支援的參數構建 arun 調用參數。
        
        Args:
            url: 目標 URL
            supported_params: 支援的參數名稱集合
            
        Returns:
            arun 調用參數字典
        """
        params = {'url': url}
        
        # 只添加支援的參數
        if 'timeout' in supported_params and self.timeout:
            params['timeout'] = self.timeout
            
        if 'extra_headers' in supported_params and self.user_agent:
            params['extra_headers'] = {'User-Agent': self.user_agent}
        elif 'headers' in supported_params and self.user_agent:
            # 某些版本可能使用 headers 而不是 extra_headers
            params['headers'] = {'User-Agent': self.user_agent}
        elif 'user_agent' in supported_params and self.user_agent:
            # 或者直接支持 user_agent 參數
            params['user_agent'] = self.user_agent
        
        return params
    
    def _is_js_related_error(self, error: Exception) -> bool:
        """
        判斷錯誤是否與 JavaScript 渲染相關。
        
        Args:
            error: 異常對象
            
        Returns:
            是否為 JS 相關錯誤
        """
        error_str = str(error).lower()
        js_error_keywords = [
            'playwright', 'chromium', 'browser', 
            'executable not found', 'browser not found',
            'timeout waiting for', 'navigation timeout',
            'browser context', 'page not found',
            'connection refused', 'websocket'
        ]
        
        return any(keyword in error_str for keyword in js_error_keywords)
    
    def reset_js_support_cache(self):
        """
        重置 JavaScript 支援緩存標記。
        
        如果環境改變（例如安裝了 Playwright）或想要重新嘗試 JS 渲染，
        可以調用此方法清除緩存。
        """
        self._js_unsupported = False
        self._logger.info("已重置 JavaScript 支援緩存，後續將重新嘗試 JS 渲染")
    
    def _import_crawl4ai(self):
        """延遲導入 crawl4ai，便於測試時 mock。"""
        try:
            import crawl4ai
            self._logger.debug("成功導入 crawl4ai")
            return crawl4ai
        except ImportError as e:
            self._logger.error(f"無法導入 crawl4ai：{e}")
            raise ImportError("crawl4ai is required. Install with: pip install crawl4ai>=0.7.0") from e
    
    def _build_crawler_config(self) -> dict:
        """構建 Crawl4AI AsyncWebCrawler 的配置。"""
        config = {
            'headless': True,  # 無頭模式
            'verbose': self._logger.isEnabledFor(logging.DEBUG),  # 調試模式
        }
        
        # JavaScript 渲染配置
        if self.javascript_enabled:
            try:
                # 嘗試啟用 JavaScript，如果失敗則降級
                config['browser_type'] = 'chromium'  # 使用 Chromium 進行 JS 渲染
                self._logger.debug("啟用 JavaScript 渲染")
            except Exception as e:
                self._logger.warning(f"JavaScript 渲染配置失敗，降級至非 JS 模式：{e}")
                self.javascript_enabled = False
        
        return config
    
    def _classify_crawl_error(self, error_message: str) -> ErrorType:
        """根據 crawl4ai 錯誤訊息分類錯誤類型。"""
        error_msg_lower = error_message.lower()
        
        if 'timeout' in error_msg_lower:
            return ErrorType.TIMEOUT_ERROR
        elif any(code in error_msg_lower for code in ['404', 'not found']):
            return ErrorType.HTTP_404_ERROR
        elif any(code in error_msg_lower for code in ['403', 'forbidden']):
            return ErrorType.HTTP_403_ERROR
        elif any(code in error_msg_lower for code in ['429', 'rate limit', 'too many requests']):
            return ErrorType.HTTP_429_ERROR
        elif any(code in error_msg_lower for code in ['503', 'service unavailable']):
            return ErrorType.HTTP_503_ERROR
        elif 'connection' in error_msg_lower or 'network' in error_msg_lower:
            return ErrorType.NETWORK_ERROR
        else:
            return ErrorType.PARSE_ERROR  # 其他爬取錯誤歸類為解析錯誤
    
    def _validate_content(self, url: str, markdown_content: str) -> Optional[CrawlResult]:
        """
        驗證爬取的內容是否有效。
        
        Args:
            url: 目標 URL
            markdown_content: 爬取的 Markdown 內容
            
        Returns:
            如果內容無效，返回失敗的 CrawlResult；如果有效，返回 None
        """
        # 檢查內容是否為空
        if not markdown_content or not markdown_content.strip():
            self._logger.warning(f"爬取內容為空：{url}")
            return CrawlResult(
                url=url,
                markdown="",
                status="failed",
                error=ErrorType.INVALID_CONTENT.value,
                timestamp=datetime.now()
            )
        
        # 檢查內容長度是否超出限制
        if len(markdown_content) > self._config.MAX_CONTENT_LENGTH:
            self._logger.warning(
                f"爬取內容過長：{url}，長度：{len(markdown_content)}，"
                f"限制：{self._config.MAX_CONTENT_LENGTH}"
            )
            return CrawlResult(
                url=url,
                markdown="",
                status="failed",
                error=ErrorType.CONTENT_TOO_LARGE.value,
                timestamp=datetime.now()
            )
        
        # 內容有效
        return None
