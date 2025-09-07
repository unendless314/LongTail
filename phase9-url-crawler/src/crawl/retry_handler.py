"""RetryHandler - 重試處理"""

from typing import Optional, Callable, Any


class RetryHandler:
    """重試處理器"""
    
    def retry_crawl(self, crawl_func: Callable, url: str, 
                   max_attempts: Optional[int] = None,
                   retry_interval: Optional[int] = None) -> Any:
        """重試網頁爬取操作，網絡不穩定時重試
        
        Args:
            crawl_func: 爬取函數
            url: 目標 URL
            max_attempts: 最大重試次數，None 時使用 CRAWL_RETRIES 環境變數（預設 3）
            retry_interval: 重試間隔秒數，None 時使用 CRAWL_WAIT_TIME 環境變數（預設 2 秒）
        """
        raise NotImplementedError("RetryHandler.retry_crawl() - To be implemented")
    
    def should_retry(self, error: Exception) -> bool:
        """判斷錯誤類型是否應該重試（503、超時可重試，404、403不重試）"""
        raise NotImplementedError("RetryHandler.should_retry() - To be implemented")