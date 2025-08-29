"""
Robots.txt 檢查器

實作 robots.txt 合規性檢查，確保爬蟲行為符合網站的爬蟲政策。

功能：
- 解析和快取 robots.txt
- 檢查特定 URL 的爬取權限
- 支援用戶代理匹配
- 異步操作和緩存機制
- 錯誤處理和備用策略
"""

import asyncio
import time

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    aiohttp = None
from typing import Dict, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RobotsInfo:
    """Robots.txt 資訊"""
    domain: str
    content: Optional[str] = None
    parser: Optional[RobotFileParser] = None
    last_updated: Optional[float] = None
    fetch_error: Optional[str] = None
    
    @property
    def is_valid(self) -> bool:
        return self.parser is not None
    
    @property
    def is_expired(self, max_age_seconds: int = 3600) -> bool:
        if self.last_updated is None:
            return True
        return (time.time() - self.last_updated) > max_age_seconds


class RobotsChecker:
    """
    Robots.txt 檢查器
    
    負責檢查網站的 robots.txt 文件並判斷是否允許爬取特定 URL
    """
    
    def __init__(self, user_agent: str = "*", timeout_seconds: int = 10, 
                 cache_max_age: int = 3600):
        """
        初始化 robots.txt 檢查器
        
        Args:
            user_agent: 爬蟲的 User-Agent 字串
            timeout_seconds: 請求超時時間
            cache_max_age: 快取最大年齡（秒）
        """
        self.user_agent = user_agent
        self.timeout_seconds = timeout_seconds
        self.cache_max_age = cache_max_age
        
        # 快取已解析的 robots.txt
        self._robots_cache: Dict[str, RobotsInfo] = {}
        
        # HTTP 會話
        self._session = None
        
        # 統計
        self.stats = {
            'total_checks': 0,
            'cache_hits': 0,
            'fetch_attempts': 0,
            'fetch_successes': 0,
            'allows': 0,
            'denies': 0,
        }
        
        logger.info(f"RobotsChecker 初始化: User-Agent='{user_agent}', timeout={timeout_seconds}s")
    
    async def _get_session(self):
        """獲取或建立 HTTP 會話"""
        if not AIOHTTP_AVAILABLE:
            raise RuntimeError("aiohttp 不可用，無法進行 HTTP 請求")
            
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
            headers = {'User-Agent': self.user_agent}
            self._session = aiohttp.ClientSession(timeout=timeout, headers=headers)
        return self._session
    
    async def _close_session(self):
        """關閉 HTTP 會話"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    def _get_domain(self, url: str) -> str:
        """從 URL 中提取域名"""
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}"
        except Exception:
            return ""
    
    def _get_robots_url(self, domain: str) -> str:
        """構造 robots.txt URL"""
        return urljoin(domain.rstrip('/'), '/robots.txt')
    
    async def _fetch_robots_txt(self, domain: str) -> RobotsInfo:
        """
        獲取並解析 robots.txt
        
        Args:
            domain: 目標域名
            
        Returns:
            RobotsInfo 實例
        """
        robots_url = self._get_robots_url(domain)
        robots_info = RobotsInfo(domain=domain)
        
        try:
            self.stats['fetch_attempts'] += 1
            session = await self._get_session()
            
            logger.debug(f"獲取 robots.txt: {robots_url}")
            
            async with session.get(robots_url) as response:
                if response.status == 200:
                    content = await response.text()
                    robots_info.content = content
                    robots_info.last_updated = time.time()
                    
                    # 解析 robots.txt
                    parser = RobotFileParser()
                    parser.set_url(robots_url)
                    
                    # 手動設置內容而不是通過 URL 讀取
                    parser._read_lines(content.splitlines())
                    
                    robots_info.parser = parser
                    self.stats['fetch_successes'] += 1
                    
                    logger.debug(f"成功解析 robots.txt: {domain}")
                    
                elif response.status == 404:
                    # robots.txt 不存在，創建一個允許所有的解析器
                    robots_info.content = ""
                    robots_info.last_updated = time.time()
                    
                    parser = RobotFileParser()
                    parser.set_url(robots_url)
                    parser._read_lines([])  # 空的 robots.txt 預設允許所有
                    
                    robots_info.parser = parser
                    self.stats['fetch_successes'] += 1
                    
                    logger.debug(f"robots.txt 不存在，預設允許: {domain}")
                    
                else:
                    robots_info.fetch_error = f"HTTP {response.status}"
                    logger.warning(f"無法獲取 robots.txt {robots_url}: HTTP {response.status}")
                    
        except asyncio.TimeoutError:
            robots_info.fetch_error = "請求超時"
            logger.warning(f"獲取 robots.txt 超時: {robots_url}")
            
        except Exception as e:
            robots_info.fetch_error = str(e)
            logger.warning(f"獲取 robots.txt 失敗 {robots_url}: {e}")
        
        return robots_info
    
    async def _get_robots_info(self, domain: str, force_refresh: bool = False) -> RobotsInfo:
        """
        獲取 robots.txt 資訊（優先從快取）
        
        Args:
            domain: 目標域名
            force_refresh: 是否強制重新獲取
            
        Returns:
            RobotsInfo 實例
        """
        # 檢查快取
        if not force_refresh and domain in self._robots_cache:
            robots_info = self._robots_cache[domain]
            if not robots_info.is_expired(self.cache_max_age):
                self.stats['cache_hits'] += 1
                return robots_info
        
        # 獲取新的 robots.txt
        robots_info = await self._fetch_robots_txt(domain)
        self._robots_cache[domain] = robots_info
        
        return robots_info
    
    async def can_fetch(self, url: str, user_agent: Optional[str] = None) -> bool:
        """
        檢查是否可以爬取指定 URL
        
        Args:
            url: 目標 URL
            user_agent: 用戶代理（預設使用初始化時的值）
            
        Returns:
            是否允許爬取
        """
        self.stats['total_checks'] += 1
        
        try:
            domain = self._get_domain(url)
            if not domain:
                logger.warning(f"無法解析域名: {url}")
                return False
            
            robots_info = await self._get_robots_info(domain)
            
            if not robots_info.is_valid:
                # robots.txt 無法獲取或解析，採用寬鬆政策
                logger.debug(f"robots.txt 無效，預設允許: {url}")
                self.stats['allows'] += 1
                return True
            
            # 檢查權限
            ua = user_agent or self.user_agent
            can_access = robots_info.parser.can_fetch(ua, url)
            
            if can_access:
                self.stats['allows'] += 1
                logger.debug(f"robots.txt 允許: {url}")
            else:
                self.stats['denies'] += 1
                logger.debug(f"robots.txt 禁止: {url}")
            
            return can_access
            
        except Exception as e:
            logger.error(f"檢查 robots.txt 時發生錯誤 {url}: {e}")
            # 發生錯誤時採用寬鬆政策
            self.stats['allows'] += 1
            return True
    
    async def get_crawl_delay(self, url: str, user_agent: Optional[str] = None) -> Optional[float]:
        """
        獲取建議的爬取延遲時間
        
        Args:
            url: 目標 URL
            user_agent: 用戶代理
            
        Returns:
            建議的延遲時間（秒），None 表示沒有指定
        """
        try:
            domain = self._get_domain(url)
            if not domain:
                return None
            
            robots_info = await self._get_robots_info(domain)
            
            if not robots_info.is_valid:
                return None
            
            ua = user_agent or self.user_agent
            delay = robots_info.parser.crawl_delay(ua)
            
            if delay is not None:
                logger.debug(f"robots.txt 建議延遲 {domain}: {delay}s")
            
            return delay
            
        except Exception as e:
            logger.error(f"獲取 crawl-delay 時發生錯誤 {url}: {e}")
            return None
    
    async def get_sitemaps(self, domain: str) -> list:
        """
        獲取 robots.txt 中指定的站點地圖 URL
        
        Args:
            domain: 目標域名
            
        Returns:
            站點地圖 URL 列表
        """
        try:
            robots_info = await self._get_robots_info(domain)
            
            if not robots_info.is_valid:
                return []
            
            sitemaps = []
            if hasattr(robots_info.parser, 'site_maps'):
                sitemaps = list(robots_info.parser.site_maps())
            
            logger.debug(f"找到 {len(sitemaps)} 個站點地圖: {domain}")
            return sitemaps
            
        except Exception as e:
            logger.error(f"獲取站點地圖時發生錯誤 {domain}: {e}")
            return []
    
    def get_cache_info(self) -> Dict[str, Dict]:
        """獲取快取資訊"""
        cache_info = {}
        for domain, robots_info in self._robots_cache.items():
            cache_info[domain] = {
                'is_valid': robots_info.is_valid,
                'is_expired': robots_info.is_expired(self.cache_max_age),
                'last_updated': robots_info.last_updated,
                'fetch_error': robots_info.fetch_error,
                'content_length': len(robots_info.content) if robots_info.content else 0,
            }
        return cache_info
    
    def clear_cache(self, domain: Optional[str] = None):
        """
        清除快取
        
        Args:
            domain: 特定域名（None 表示清除所有）
        """
        if domain:
            self._robots_cache.pop(domain, None)
            logger.info(f"已清除 robots.txt 快取: {domain}")
        else:
            self._robots_cache.clear()
            logger.info("已清除所有 robots.txt 快取")
    
    def get_stats(self) -> Dict:
        """獲取統計資訊"""
        total_checks = self.stats['total_checks']
        stats = self.stats.copy()
        
        if total_checks > 0:
            stats['cache_hit_rate'] = self.stats['cache_hits'] / total_checks
            stats['allow_rate'] = self.stats['allows'] / total_checks
            stats['deny_rate'] = self.stats['denies'] / total_checks
        
        if self.stats['fetch_attempts'] > 0:
            stats['fetch_success_rate'] = self.stats['fetch_successes'] / self.stats['fetch_attempts']
        
        return stats
    
    async def close(self):
        """關閉檢查器，清理資源"""
        await self._close_session()
        logger.info("RobotsChecker 已關閉")


# 便利函數
async def check_robots_permission(url: str, user_agent: str = "*") -> bool:
    """檢查 robots.txt 權限的便利函數"""
    checker = RobotsChecker(user_agent=user_agent)
    try:
        return await checker.can_fetch(url)
    finally:
        await checker.close()