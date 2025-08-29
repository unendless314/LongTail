"""
爬蟲模組

實作智能爬蟲系統，包含多層降級策略：
1. Crawl4AI - 主要爬蟲，支援 JavaScript 和複雜頁面處理
2. requests - 備用爬蟲，用於簡單頁面
3. Playwright - 終極備用，處理最複雜的 SPA 應用

主要功能：
- 異步高效爬取
- 反機器人檢測
- 速率限制和 robots.txt 合規
- Markdown 格式輸出（AI 友好）
- 錯誤處理和重試機制
"""

from .crawl4ai_crawler import (
    Crawl4AICrawler,
    CrawlerConfig,
    CrawlResult,
    create_crawler,
    quick_crawl,
)

# 懶惰導入 requests 爬蟲，避免可選依賴問題
try:
    from .requests_crawler import (
        RequestsCrawler,
        create_requests_crawler,
        quick_crawl_with_requests,
    )
    REQUESTS_CRAWLER_AVAILABLE = True
except ImportError:
    # 為了保持相容性，創建虛擬類別
    class RequestsCrawler:
        def __init__(self, *args, **kwargs):
            raise ImportError("RequestsCrawler requires aiohttp, bs4, and html2text")
    
    def create_requests_crawler(*args, **kwargs):
        raise ImportError("RequestsCrawler requires aiohttp, bs4, and html2text")
    
    def quick_crawl_with_requests(*args, **kwargs):
        raise ImportError("RequestsCrawler requires aiohttp, bs4, and html2text")
    
    REQUESTS_CRAWLER_AVAILABLE = False

__all__ = [
    'Crawl4AICrawler',
    'RequestsCrawler',
    'CrawlerConfig', 
    'CrawlResult',
    'create_crawler',
    'create_requests_crawler',
    'quick_crawl',
    'quick_crawl_with_requests',
    'REQUESTS_CRAWLER_AVAILABLE',
]