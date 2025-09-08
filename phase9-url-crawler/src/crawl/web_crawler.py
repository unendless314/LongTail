"""WebCrawler - 網頁爬取"""

from typing import Optional
from src.models import CrawlResult


class WebCrawler:
    """網頁爬取器"""
    
    def __init__(self, 
                 timeout: Optional[int] = None, 
                 user_agent: Optional[str] = None,
                 javascript_enabled: Optional[bool] = None):
        """初始化爬取器配置
        
        Args:
            timeout: 超時時間，None 時使用 CRAWL_TIMEOUT 環境變數（預設 30 秒）
            user_agent: User Agent，None 時使用 CRAWL_USER_AGENT 環境變數
            javascript_enabled: 是否啟用 JavaScript 渲染，None 時使用 CRAWL_JAVASCRIPT 環境變數（預設 True）
        """
        self.timeout = timeout
        self.user_agent = user_agent
        self.javascript_enabled = javascript_enabled
        
    def crawl(self, url: str) -> CrawlResult:
        """爬取單個 URL，返回 Markdown 格式內容"""
        raise NotImplementedError("WebCrawler.crawl() - To be implemented")
