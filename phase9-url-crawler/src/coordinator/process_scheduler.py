"""ProcessScheduler - 處理協調"""

from typing import Optional, Dict
from src.input.sqlite_reader import SQLiteReader
from src.crawl.web_crawler import WebCrawler
from src.llm.api_client import LLMClient
from src.storage.raw_storage import RawStorage
from src.storage.processed_storage import ProcessedStorage


class ProcessScheduler:
    """處理流程協調器"""
    
    def __init__(self, 
                 sqlite_reader: SQLiteReader,
                 web_crawler: WebCrawler,
                 llm_client: LLMClient,
                 raw_storage: RawStorage,
                 processed_storage: ProcessedStorage):
        """初始化處理協調器"""
        self.sqlite_reader = sqlite_reader
        self.web_crawler = web_crawler
        self.llm_client = llm_client
        self.raw_storage = raw_storage
        self.processed_storage = processed_storage
    
    def get_next_article(self) -> Optional[Dict]:
        """獲取下一個待處理的文章"""
        raise NotImplementedError("ProcessScheduler.get_next_article() - To be implemented")
    
    def mark_completed(self, article_id: int, success: bool) -> None:
        """標記文章處理完成"""
        raise NotImplementedError("ProcessScheduler.mark_completed() - To be implemented")
        
    def mark_failed(self, article_id: int, error: str) -> None:
        """標記文章處理失敗"""
        raise NotImplementedError("ProcessScheduler.mark_failed() - To be implemented")
