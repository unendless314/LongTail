"""RetryHandler - 重試處理器，實現指數退避和抖動策略"""

import time
import random
import logging
from typing import Optional, Callable, Any, Union, TypeVar, TYPE_CHECKING

from src.config import Config
from src.errors import ErrorType, RetryPolicy, map_exception_to_error_type

if TYPE_CHECKING:
    from src.models import CrawlResult

# 泛型類型變數，用於支持通用重試器
T = TypeVar('T')


class RetryHandler:
    """
    重試處理器，實現指數退避 + 抖動重試策略。
    
    重試語義：max_attempts=3 意味著最多 3 次嘗試 (1 次初試 + 2 次重試)
    退避策略：sleep = min(base * 2^(attempt-1), cap) + jitter(±10%)
    """
    
    def __init__(self, 
                 config: Optional[Config] = None,
                 base_interval: float = 2.0,
                 max_sleep_cap: float = 60.0,
                 jitter_percent: float = 0.1):
        """
        初始化重試處理器。
        
        Args:
            config: 配置實例，None 時創建新實例
            base_interval: 基礎重試間隔（秒），用於指數退避計算
            max_sleep_cap: 最大睡眠時間上限（秒），防止退避時間過長
            jitter_percent: 抖動百分比 (0.1 = ±10%)
        """
        self._config = config or Config()
        self._base_interval = base_interval
        self._max_sleep_cap = max_sleep_cap
        self._jitter_percent = jitter_percent
        self._logger = logging.getLogger('phase9.crawl.retry_handler')
    
    def retry_crawl(self, crawl_func: Callable[[str], T], url: str, 
                   max_attempts: Optional[int] = None,
                   retry_interval: Optional[int] = None) -> T:
        """
        重試網頁爬取操作，適用於網絡不穩定情況。
        
        重試語義：max_attempts=3 → 最多嘗試 3 次 (1 初試 + 2 重試)
        退避策略：指數退避 + 抖動，避免驚群效應
        
        Args:
            crawl_func: 爬取函數 (url: str) -> CrawlResult
            url: 目標 URL
            max_attempts: 最大嘗試次數，None 時使用 CRAWL_RETRIES 配置（預設 3）
            retry_interval: 棄用參數，為兼容性保留，實際使用指數退避策略
            
        Returns:
            最後一次爬取結果（成功或失敗）
            
        Raises:
            Exception: 不可重試錯誤會立即拋出，不消耗重試次數
        """
        max_attempts = max_attempts or self._config.CRAWL_RETRIES
        last_result = None
        last_exception = None
        
        self._logger.info(f"開始重試爬取：{url}，最多嘗試 {max_attempts} 次")
        
        for attempt in range(1, max_attempts + 1):
            try:
                self._logger.debug(f"嘗試 {attempt}/{max_attempts}：{url}")
                result = crawl_func(url)
                
                # 成功時立即返回
                if result.status == 'success':
                    self._logger.info(f"爬取成功：{url}，嘗試次數：{attempt}")
                    return result
                
                # 爬取函數返回失敗結果，檢查是否應該重試
                if result.error:
                    try:
                        error_type = ErrorType(result.error)
                        if not RetryPolicy.should_retry(error_type):
                            self._logger.info(f"不可重試錯誤，放棄：{url}，錯誤：{result.error}")
                            return result
                    except ValueError:
                        # result.error 不是有效的 ErrorType，記錄並按網絡錯誤處理
                        self._logger.warning(f"未知錯誤類型：{result.error}，按網絡錯誤處理")
                
                last_result = result
                
                # 如果不是最後一次嘗試，進行退避等待
                if attempt < max_attempts:
                    sleep_time = self._calculate_backoff_sleep(attempt)
                    self._logger.info(f"嘗試 {attempt} 失敗，{sleep_time:.2f}秒後重試：{url}")
                    time.sleep(sleep_time)
                else:
                    self._logger.error(f"所有重試耗盡，放棄：{url}")
                    
            except Exception as e:
                last_exception = e
                error_type = map_exception_to_error_type(e)
                
                # 不可重試錯誤立即拋出，不消耗重試次數
                if not RetryPolicy.should_retry(error_type):
                    self._logger.error(f"不可重試異常，立即拋出：{url}，異常：{e}")
                    raise
                
                self._logger.warning(f"嘗試 {attempt} 拋出異常：{url}，異常：{e}")
                
                # 如果不是最後一次嘗試，進行退避等待
                if attempt < max_attempts:
                    sleep_time = self._calculate_backoff_sleep(attempt)
                    self._logger.info(f"異常重試，{sleep_time:.2f}秒後重試：{url}")
                    time.sleep(sleep_time)
                else:
                    self._logger.error(f"所有重試耗盡，拋出最後異常：{url}")
                    raise
        
        # 如果所有嘗試都返回了失敗結果（沒有異常拋出）
        if last_result:
            return last_result
        
        # 理論上不應該到這裡，但為了安全起見
        if last_exception:
            raise last_exception
        
        raise RuntimeError(f"重試邏輯異常：{url}")
    
    def should_retry(self, error: Union[Exception, ErrorType, str]) -> bool:
        """
        判斷錯誤類型是否應該重試。
        
        此方法是 RetryPolicy.should_retry() 的便利包裝器，
        同時支持 Exception, ErrorType 和 str 類型的錯誤。
        
        Args:
            error: 錯誤實例、ErrorType 枚舉或錯誤字串
            
        Returns:
            True if should retry, False otherwise
            
        Examples:
            >>> handler = RetryHandler()
            >>> handler.should_retry(TimeoutError())  # True
            >>> handler.should_retry(ErrorType.HTTP_404_ERROR)  # False
            >>> handler.should_retry("timeout_error")  # True
        """
        if isinstance(error, Exception):
            error_type = map_exception_to_error_type(error)
        elif isinstance(error, ErrorType):
            error_type = error
        elif isinstance(error, str):
            try:
                error_type = ErrorType(error)
            except ValueError:
                # 未知錯誤字串，預設不重試
                self._logger.warning(f"未知錯誤字串：{error}，預設不重試")
                return False
        else:
            self._logger.warning(f"不支援的錯誤類型：{type(error)}，預設不重試")
            return False
        
        return RetryPolicy.should_retry(error_type)
    
    def _calculate_backoff_sleep(self, attempt: int) -> float:
        """
        計算指數退避 + 抖動的睡眠時間。
        
        公式：sleep = min(base * 2^(attempt-1), cap) + jitter(±10%)
        
        Args:
            attempt: 當前嘗試次數 (1, 2, 3, ...)
            
        Returns:
            計算後的睡眠時間（秒）
        """
        # 指數退避：base * 2^(attempt-1)
        exponential_sleep = self._base_interval * (2 ** (attempt - 1))
        
        # 應用最大睡眠時間上限
        capped_sleep = min(exponential_sleep, self._max_sleep_cap)
        
        # 添加抖動：±jitter_percent
        jitter_range = capped_sleep * self._jitter_percent
        jitter = random.uniform(-jitter_range, jitter_range)
        
        final_sleep = max(0.1, capped_sleep + jitter)  # 最小睡眠時間 0.1 秒
        
        return final_sleep
    
    # 提供專門針對 CrawlResult 的類型化方法，方便 IDE 類型推斷
    def retry_crawl_with_result(self, crawl_func: Callable[[str], 'CrawlResult'], url: str, 
                               max_attempts: Optional[int] = None) -> 'CrawlResult':
        """
        專門針對爬取操作的類型化重試方法。
        
        Args:
            crawl_func: 爬取函數 (url: str) -> CrawlResult
            url: 目標 URL
            max_attempts: 最大嘗試次數，None 時使用 CRAWL_RETRIES 配置
            
        Returns:
            CrawlResult: 爬取結果
        """
        return self.retry_crawl(crawl_func, url, max_attempts)
