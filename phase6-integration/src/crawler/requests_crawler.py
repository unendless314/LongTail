"""
Requests 備用爬蟲模組

基於 requests + BeautifulSoup 的輕量級爬蟲，作為 Crawl4AI 的備用方案。

主要功能：
- 簡單可靠的 HTTP 請求
- HTML 到 Markdown 轉換
- 基本的內容清理
- 統一的 CrawlResult 輸出格式
- 錯誤處理和超時控制

設計原則：
- 輕量級和穩定性優先
- 與 Crawl4AI 爬蟲保持介面一致
- 處理 JavaScript 無關的靜態內容
"""

import aiohttp
import asyncio
import time
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from urllib.parse import urljoin, urlparse

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    BeautifulSoup = None

try:
    import html2text
    HTML2TEXT_AVAILABLE = True
except ImportError:
    HTML2TEXT_AVAILABLE = False
    html2text = None

try:
    from ..core.models import Article
    from .crawl4ai_crawler import CrawlResult, CrawlerConfig
    from ..utils.rate_limiter import RateLimiter
    from ..utils.robots_checker import RobotsChecker
except ImportError:
    # 備用導入用於獨立測試
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from core.models import Article
    from crawler.crawl4ai_crawler import CrawlResult, CrawlerConfig
    from utils.rate_limiter import RateLimiter
    from utils.robots_checker import RobotsChecker

logger = logging.getLogger(__name__)


class RequestsCrawler:
    """
    Requests + BeautifulSoup 備用爬蟲
    
    提供基本的網頁抓取功能，作為 Crawl4AI 的備用方案
    """
    
    def __init__(self, config: Optional[CrawlerConfig] = None):
        self.config = config or CrawlerConfig()
        
        # 檢查依賴
        if not BS4_AVAILABLE:
            logger.warning("BeautifulSoup4 不可用，內容解析功能受限")
        if not HTML2TEXT_AVAILABLE:
            logger.warning("html2text 不可用，Markdown 轉換功能受限")
        
        # 速率限制器（與主爬蟲共享配置）
        self.rate_limiter = RateLimiter(
            requests_per_second=1.0 / self.config.delay_between_requests
        )
        
        # Robots 檢查器
        try:
            if self.config.respect_robots_txt:
                self.robots_checker = RobotsChecker()
            else:
                self.robots_checker = None
        except Exception as e:
            logger.warning(f"無法創建 RobotsChecker: {e}")
            self.robots_checker = None
        
        # HTTP 會話配置
        self.session = None
        
        # 統計資訊
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'total_response_time': 0.0,
        }
        
        logger.info("RequestsCrawler 初始化完成")
    
    async def _get_session(self):
        """獲取或創建 HTTP 會話"""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout_seconds)
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; Phase6Crawler/1.0)',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            self.session = aiohttp.ClientSession(timeout=timeout, headers=headers)
        return self.session
    
    async def crawl_url(self, url: str, article: Optional[Article] = None) -> CrawlResult:
        """
        爬取單一 URL
        
        Args:
            url: 目標 URL
            article: 相關文章物件
            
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
                error_type="robots_forbidden",
                engine='requests'
            )
        
        # 速率限制（域名感知）
        await self.rate_limiter.wait_if_needed(url)
        
        try:
            session = await self._get_session()
            
            async with session.get(url) as response:
                response_time = time.time() - start_time
                
                if response.status == 200:
                    html_content = await response.text()
                    
                    # 解析內容
                    result = await self._process_html_content(
                        url, html_content, response.status, response_time
                    )
                    
                    self.stats['successful_requests'] += 1
                    self.stats['total_response_time'] += response_time
                    
                    return result
                    
                else:
                    self.stats['failed_requests'] += 1
                    return CrawlResult(
                        url=url,
                        success=False,
                        status_code=response.status,
                        response_time=response_time,
                        error_message=f"HTTP {response.status}",
                        error_type="http_error",
                        engine='requests'
                    )
                    
        except asyncio.TimeoutError:
            response_time = time.time() - start_time
            self.stats['failed_requests'] += 1
            return CrawlResult(
                url=url,
                success=False,
                response_time=response_time,
                error_message="請求超時",
                error_type="timeout",
                engine='requests'
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            self.stats['failed_requests'] += 1
            logger.error(f"Requests 爬取失敗 {url}: {e}")
            return CrawlResult(
                url=url,
                success=False,
                response_time=response_time,
                error_message=str(e),
                error_type="requests_exception",
                engine='requests'
            )
    
    async def _process_html_content(self, url: str, html: str, status_code: int, 
                                   response_time: float) -> CrawlResult:
        """處理 HTML 內容並轉換為 Markdown"""
        
        if not BS4_AVAILABLE:
            # 沒有 BeautifulSoup，只能返回原始 HTML
            return CrawlResult(
                url=url,
                success=True,
                content=html[:self.config.max_content_length],  # 截斷
                raw_html=html,
                title=self._extract_title_simple(html),
                status_code=status_code,
                response_time=response_time,
                content_length=len(html),
                crawl_timestamp=datetime.now(),
                engine='requests',
            )
        
        try:
            # 使用 BeautifulSoup 解析
            soup = BeautifulSoup(html, 'html.parser')
            
            # 清理不需要的標籤
            for tag in soup(['script', 'style', 'nav', 'footer', 'aside'] + 
                           self.config.excluded_tags):
                tag.decompose()
            
            # 提取基本資訊
            title = self._extract_title(soup)
            description = self._extract_description(soup)
            links = self._extract_links(soup, url)
            images = self._extract_images(soup, url)
            
            # 轉換為 Markdown
            if HTML2TEXT_AVAILABLE:
                content = self._html_to_markdown(soup)
            else:
                content = soup.get_text(strip=True, separator='\n')
            
            # 內容長度限制
            if len(content) > self.config.max_content_length:
                content = content[:self.config.max_content_length] + "\n\n[內容已截斷...]"
            
            return CrawlResult(
                url=url,
                success=True,
                content=content,
                raw_html=html,
                title=title,
                description=description,
                links=links,
                images=images,
                status_code=status_code,
                response_time=response_time,
                content_length=len(content),
                crawl_timestamp=datetime.now(),
                engine='requests',
            )
            
        except Exception as e:
            logger.error(f"HTML 處理失敗 {url}: {e}")
            return CrawlResult(
                url=url,
                success=False,
                error_message=f"HTML 處理失敗: {e}",
                error_type="html_processing_error",
                response_time=response_time,
                engine='requests',
            )
    
    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """提取頁面標題"""
        # 嘗試多種方式提取標題
        title_candidates = [
            soup.find('title'),
            soup.find('h1'),
            soup.find('meta', attrs={'property': 'og:title'}),
            soup.find('meta', attrs={'name': 'title'}),
        ]
        
        for candidate in title_candidates:
            if candidate:
                if candidate.name == 'meta':
                    title = candidate.get('content', '').strip()
                else:
                    title = candidate.get_text(strip=True)
                
                if title:
                    return title[:200]  # 限制長度
        
        return None
    
    def _extract_title_simple(self, html: str) -> Optional[str]:
        """簡單的標題提取（無 BeautifulSoup）"""
        import re
        match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE | re.DOTALL)
        return match.group(1).strip() if match else None
    
    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """提取頁面描述"""
        desc_candidates = [
            soup.find('meta', attrs={'name': 'description'}),
            soup.find('meta', attrs={'property': 'og:description'}),
        ]
        
        for candidate in desc_candidates:
            if candidate:
                desc = candidate.get('content', '').strip()
                if desc:
                    return desc[:500]  # 限制長度
        
        return None
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """提取頁面連結"""
        links = []
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag.get('href')
            text = a_tag.get_text(strip=True)
            
            if href:
                # 轉換為絕對 URL
                absolute_url = urljoin(base_url, href)
                links.append({
                    'href': absolute_url,
                    'text': text,
                    'type': 'internal' if self._is_internal_link(absolute_url, base_url) else 'external'
                })
        
        return links[:50]  # 限制數量
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """提取頁面圖片"""
        images = []
        
        for img_tag in soup.find_all('img', src=True):
            src = img_tag.get('src')
            alt = img_tag.get('alt', '')
            
            if src:
                # 轉換為絕對 URL
                absolute_url = urljoin(base_url, src)
                images.append({
                    'src': absolute_url,
                    'alt': alt,
                    'score': 1.0  # 簡化評分
                })
        
        return images[:20]  # 限制數量
    
    def _is_internal_link(self, link_url: str, base_url: str) -> bool:
        """判斷是否為內部連結"""
        try:
            link_domain = urlparse(link_url).netloc
            base_domain = urlparse(base_url).netloc
            return link_domain == base_domain
        except:
            return False
    
    def _html_to_markdown(self, soup: BeautifulSoup) -> str:
        """轉換 HTML 為 Markdown"""
        if not HTML2TEXT_AVAILABLE:
            return soup.get_text(strip=True, separator='\n')
        
        try:
            h = html2text.HTML2Text()
            h.ignore_links = False
            h.ignore_images = False
            h.body_width = 0  # 不自動換行
            
            return h.handle(str(soup))
        except Exception as e:
            logger.warning(f"Markdown 轉換失敗，使用純文字: {e}")
            return soup.get_text(strip=True, separator='\n')
    
    async def crawl_multiple_urls(self, urls: List[str], articles: Optional[List[Article]] = None,
                                  max_concurrent: Optional[int] = None) -> List[CrawlResult]:
        """
        並發爬取多個 URL
        
        Args:
            urls: URL 列表
            articles: 相關文章列表
            max_concurrent: 最大並發數
            
        Returns:
            CrawlResult 列表
        """
        if articles and len(articles) != len(urls):
            articles = None
        
        # 並發數限制
        concurrent_limit = max_concurrent or 3  # requests 爬蟲較保守
        semaphore = asyncio.Semaphore(concurrent_limit)
        
        async def crawl_with_semaphore(url: str, article: Optional[Article] = None):
            async with semaphore:
                return await self.crawl_url(url, article)
        
        tasks = []
        for i, url in enumerate(urls):
            article = articles[i] if articles else None
            task = crawl_with_semaphore(url, article)
            tasks.append(task)
        
        logger.info(f"Requests 爬蟲開始並發爬取 {len(urls)} 個 URL (最大並發: {concurrent_limit})")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理異常
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append(CrawlResult(
                    url=urls[i],
                    success=False,
                    error_message=str(result),
                    error_type="async_exception",
                    engine='requests'
                ))
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取統計資訊"""
        total_requests = self.stats['total_requests']
        if total_requests == 0:
            return self.stats.copy()
        
        return {
            **self.stats,
            'success_rate': self.stats['successful_requests'] / total_requests,
            'average_response_time': self.stats['total_response_time'] / max(1, self.stats['successful_requests']),
        }
    
    async def close(self):
        """關閉爬蟲，清理資源"""
        if self.session and not self.session.closed:
            await self.session.close()
        
        if self.robots_checker:
            await self.robots_checker.close()
        
        logger.info("RequestsCrawler 已關閉")


# 工廠函數
def create_requests_crawler(config: Optional[CrawlerConfig] = None) -> RequestsCrawler:
    """創建 Requests 爬蟲實例"""
    return RequestsCrawler(config)


# 便利函數
async def quick_crawl_with_requests(url: str, **config_kwargs) -> CrawlResult:
    """使用 Requests 快速爬取單一 URL"""
    config = CrawlerConfig(**config_kwargs)
    crawler = create_requests_crawler(config)
    try:
        return await crawler.crawl_url(url)
    finally:
        await crawler.close()