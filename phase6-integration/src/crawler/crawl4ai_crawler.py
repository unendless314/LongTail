"""
Crawl4AI 爬蟲核心模組

基於 Crawl4AI 框架實作的智能爬蟲，專為區塊鏈項目文章抓取優化。

主要功能：
- 異步高效網頁抓取
- Markdown 格式輸出（AI 友好）
- 智能內容過濾和清理
- 反機器人檢測
- 速率限制和 robots.txt 合規
- 錯誤處理和重試機制

設計原則：
- 優先使用 Crawl4AI 的高階功能
- 輸出結構化、標準化的內容
- 支援配置驅動的行為調整
- 容錯性和穩定性優先
"""

import asyncio
import time
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Crawl4AI imports (如果 crawl4ai 沒有安裝，我們需要處理 ImportError)
try:
    from crawl4ai import AsyncWebCrawler, CacheMode, BrowserConfig, CrawlerRunConfig
    from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
    from crawl4ai.content_filter_strategy import PruningContentFilter
    CRAWL4AI_AVAILABLE = True
except ImportError:
    CRAWL4AI_AVAILABLE = False

try:
    from ..core.models import Article
    from ..utils.rate_limiter import RateLimiter
    from ..utils.robots_checker import RobotsChecker
except ImportError:
    # 備用導入用於獨立測試
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from core.models import Article
    from utils.rate_limiter import RateLimiter
    from utils.robots_checker import RobotsChecker

logger = logging.getLogger(__name__)


@dataclass
class CrawlResult:
    """爬取結果數據結構"""
    
    url: str
    success: bool
    content: Optional[str] = None          # Markdown 格式內容
    raw_html: Optional[str] = None         # 原始 HTML
    title: Optional[str] = None            # 頁面標題
    description: Optional[str] = None      # 頁面描述
    links: Optional[List[Dict]] = None     # 提取的連結
    images: Optional[List[Dict]] = None    # 提取的圖片
    
    # 元數據
    status_code: Optional[int] = None
    response_time: float = 0.0
    content_length: int = 0
    crawl_timestamp: Optional[datetime] = None
    engine: str = 'crawl4ai'               # 爬蟲引擎標識
    
    # 錯誤資訊
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式"""
        return {
            'url': self.url,
            'success': self.success,
            'content': self.content,
            'raw_html': self.raw_html,
            'title': self.title,
            'description': self.description,
            'links': self.links or [],
            'images': self.images or [],
            'status_code': self.status_code,
            'response_time': self.response_time,
            'content_length': self.content_length,
            'crawl_timestamp': self.crawl_timestamp.isoformat() if self.crawl_timestamp else None,
            'engine': self.engine,
            'error_message': self.error_message,
            'error_type': self.error_type,
        }


@dataclass  
class CrawlerConfig:
    """爬蟲配置"""
    
    # 基本設置
    headless: bool = True
    javascript_enabled: bool = True
    timeout_seconds: int = 30
    max_content_length: int = 100000  # 100KB
    
    # 反機器人和隱私
    user_agent_mode: str = "random"  # random, static, or custom
    simulate_user: bool = True
    magic_mode: bool = True  # Crawl4AI 的反檢測功能
    
    # 內容處理
    excluded_tags: List[str] = None
    css_selector: Optional[str] = None
    remove_overlay_elements: bool = True
    
    # 速率限制
    delay_between_requests: float = 1.0
    respect_robots_txt: bool = True
    
    # 快取設置  
    cache_mode: str = "enabled"  # enabled, disabled, bypass
    
    def __post_init__(self):
        """後處理配置"""
        if self.excluded_tags is None:
            self.excluded_tags = ["nav", "footer", "aside", "header", "script", "style"]


class Crawl4AICrawler:
    """
    Crawl4AI 爬蟲實作
    
    提供高階的網頁抓取功能，專為區塊鏈項目分析優化
    """
    
    def __init__(self, config: Optional[CrawlerConfig] = None):
        self.config = config or CrawlerConfig()
        self.rate_limiter = RateLimiter(
            requests_per_second=1.0 / self.config.delay_between_requests
        )
        
        # 只有在相關模組可用時才創建 robots_checker
        try:
            if self.config.respect_robots_txt:
                self.robots_checker = RobotsChecker()
            else:
                self.robots_checker = None
        except Exception as e:
            logger.warning(f"無法創建 RobotsChecker: {e}")
            self.robots_checker = None
        
        # 統計資訊
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_response_time': 0.0,
            'cache_hits': 0,
        }
        
        # 檢查 Crawl4AI 可用性
        if not CRAWL4AI_AVAILABLE:
            logger.warning("Crawl4AI 不可用，將使用備用實作")
    
    async def crawl_url(self, url: str, article: Optional[Article] = None) -> CrawlResult:
        """
        爬取單一 URL
        
        Args:
            url: 目標 URL
            article: 相關的文章物件（用於上下文）
            
        Returns:
            CrawlResult 實例
        """
        self.stats['total_requests'] += 1
        start_time = time.time()
        
        # 檢查 robots.txt
        if self.robots_checker and not await self.robots_checker.can_fetch(url):
            logger.warning(f"Robots.txt 禁止抓取: {url}")
            return CrawlResult(
                url=url,
                success=False,
                error_message="Robots.txt 禁止抓取",
                error_type="robots_forbidden"
            )
        
        # 速率限制（域名感知）
        await self.rate_limiter.wait_if_needed(url)
        
        if CRAWL4AI_AVAILABLE:
            result = await self._crawl_with_crawl4ai(url, article)
            # 如果 Crawl4AI 失敗，嘗試 fallback
            if not result.success and result.error_type in {'crawl4ai_error', 'crawl4ai_exception'}:
                logger.info(f"Crawl4AI 失敗，嘗試 fallback: {url}")
                fallback_result = await self._crawl_with_fallback(url, article)
                if fallback_result.success:
                    # 保留原始錯誤信息但使用 fallback 結果
                    fallback_result.error_message = f"Crawl4AI failed: {result.error_message}; fallback succeeded"
                    result = fallback_result
        else:
            result = await self._crawl_with_fallback(url, article)
        
        # 更新統計
        response_time = time.time() - start_time
        result.response_time = response_time
        result.crawl_timestamp = datetime.now()
        self.stats['total_response_time'] += response_time
        
        if result.success:
            self.stats['successful_requests'] += 1
        else:
            self.stats['failed_requests'] += 1
        
        return result
    
    async def _crawl_with_crawl4ai(self, url: str, article: Optional[Article] = None) -> CrawlResult:
        """使用 Crawl4AI 進行爬取"""
        try:
            # 設置瀏覽器配置
            browser_config = BrowserConfig(
                headless=self.config.headless,
                java_script_enabled=self.config.javascript_enabled,
                user_agent_mode=self.config.user_agent_mode,
            )
            
            # 設置爬蟲配置
            cache_mode_mapping = {
                "enabled": CacheMode.ENABLED,
                "disabled": CacheMode.DISABLED, 
                "bypass": CacheMode.BYPASS
            }
            
            crawler_config = CrawlerRunConfig(
                cache_mode=cache_mode_mapping.get(self.config.cache_mode, CacheMode.ENABLED),
                excluded_tags=self.config.excluded_tags,
                css_selector=self.config.css_selector,
                remove_overlay_elements=self.config.remove_overlay_elements,
                simulate_user=self.config.simulate_user,
                magic=self.config.magic_mode,
                page_timeout=self.config.timeout_seconds * 1000,  # 轉換為毫秒
                markdown_generator=DefaultMarkdownGenerator(
                    content_filter=PruningContentFilter(
                        threshold=0.48,
                        threshold_type="fixed", 
                        min_word_threshold=10
                    ),
                    options={"ignore_links": False},  # 保留連結用於分析
                ),
            )
            
            # 執行爬取
            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=url, config=crawler_config)
                
                if result.success:
                    # 檢查內容長度限制
                    content = result.markdown.fit_markdown or result.markdown.raw_markdown
                    if len(content) > self.config.max_content_length:
                        content = content[:self.config.max_content_length] + "\n\n[內容已截斷...]"
                    
                    return CrawlResult(
                        url=url,
                        success=True,
                        content=content,
                        raw_html=result.cleaned_html,
                        title=result.metadata.get('title'),
                        description=result.metadata.get('description'),
                        links=result.links.get('internal', []) + result.links.get('external', []),
                        images=result.media.get('images', []),
                        status_code=result.status_code,
                        content_length=len(content),
                        engine='crawl4ai',
                    )
                else:
                    return CrawlResult(
                        url=url,
                        success=False,
                        error_message=getattr(result, 'error_message', 'Unknown Crawl4AI error'),
                        error_type="crawl4ai_error",
                        engine='crawl4ai',
                    )
                    
        except Exception as e:
            logger.error(f"Crawl4AI 爬取失敗 {url}: {e}")
            return CrawlResult(
                url=url,
                success=False,
                error_message=str(e),
                error_type="crawl4ai_exception",
                engine='crawl4ai',
            )
    
    async def _crawl_with_fallback(self, url: str, article: Optional[Article] = None) -> CrawlResult:
        """備用爬取實作（使用 requests 爬蟲）"""
        logger.info(f"使用 requests 備用爬取方法: {url}")
        
        try:
            # 動態導入避免循環導入
            from .requests_crawler import create_requests_crawler
            
            # 創建 requests 爬蟲
            fallback_crawler = create_requests_crawler(self.config)
            
            try:
                result = await fallback_crawler.crawl_url(url, article)
                
                # 如果成功，標記為備用方法並更新引擎標識
                if result.success:
                    logger.info(f"Requests 備用爬取成功: {url}")
                    result.engine = 'requests'
                else:
                    result.engine = 'requests'
                
                return result
                
            finally:
                await fallback_crawler.close()
                
        except Exception as e:
            logger.error(f"Requests 備用爬取也失敗 {url}: {e}")
            return CrawlResult(
                url=url,
                success=False,
                error_message=f"所有爬取方法都失敗: {e}",
                error_type="all_methods_failed",
                engine='all_failed',
            )
    
    async def crawl_multiple_urls(self, urls: List[str], articles: Optional[List[Article]] = None, 
                                  max_concurrent: Optional[int] = None) -> List[CrawlResult]:
        """
        並發爬取多個 URL（支援並發數限制）
        
        Args:
            urls: URL 列表
            articles: 相關文章列表
            max_concurrent: 最大並發數（覆蓋配置）
            
        Returns:
            CrawlResult 列表
        """
        if articles and len(articles) != len(urls):
            articles = None  # 如果長度不匹配，忽略文章列表
        
        # 確定並發數限制
        concurrent_limit = max_concurrent or 5  # 預設限制
        semaphore = asyncio.Semaphore(concurrent_limit)
        
        async def crawl_with_semaphore(url: str, article: Optional[Article] = None):
            """帶信號量的爬取函數"""
            async with semaphore:
                return await self.crawl_url(url, article)
        
        tasks = []
        for i, url in enumerate(urls):
            article = articles[i] if articles else None
            task = crawl_with_semaphore(url, article)
            tasks.append(task)
        
        logger.info(f"開始並發爬取 {len(urls)} 個 URL (最大並發: {concurrent_limit})")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理異常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(CrawlResult(
                    url=urls[i],
                    success=False,
                    error_message=str(result),
                    error_type="async_exception"
                ))
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取爬蟲統計資訊"""
        total_requests = self.stats['total_requests']
        if total_requests == 0:
            return self.stats.copy()
        
        return {
            **self.stats,
            'success_rate': self.stats['successful_requests'] / total_requests,
            'average_response_time': self.stats['total_response_time'] / total_requests,
        }
    
    def reset_stats(self):
        """重置統計資訊"""
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_response_time': 0.0,
            'cache_hits': 0,
        }


# 工廠函數
def create_crawler(config: Optional[CrawlerConfig] = None) -> Crawl4AICrawler:
    """創建爬蟲實例"""
    return Crawl4AICrawler(config)


# 便利函數
async def quick_crawl(url: str, **config_kwargs) -> CrawlResult:
    """快速爬取單一 URL 的便利函數"""
    config = CrawlerConfig(**config_kwargs)
    crawler = create_crawler(config)
    return await crawler.crawl_url(url)