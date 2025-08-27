#!/usr/bin/env python3
"""
重試機制工具模組
提供指數退避重試功能，用於提升網絡請求的穩定性
"""

import time
import logging
import functools
import random
from typing import Union, Callable, Any, Optional, Tuple
import socket
import feedparser
from urllib.error import URLError, HTTPError
from http.client import HTTPException

logger = logging.getLogger(__name__)

class RetryConfig:
    """重試配置類"""
    def __init__(self, 
                 max_retries: int = 3,
                 initial_delay: float = 1.0,
                 backoff_factor: float = 2.0,
                 max_delay: float = 30.0,
                 jitter: bool = True):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.backoff_factor = backoff_factor
        self.max_delay = max_delay
        self.jitter = jitter  # 添加隨機抖動避免驚群效應

class RetryableError(Exception):
    """可重試的錯誤基類"""
    pass

class NonRetryableError(Exception):
    """不可重試的錯誤基類"""
    pass

def is_retryable_error(exception: Exception) -> bool:
    """
    判斷錯誤是否可以重試
    
    Args:
        exception: 捕獲的異常
        
    Returns:
        bool: True如果可以重試，False否則
    """
    # 網絡相關錯誤 - 可重試
    retryable_exceptions = (
        socket.timeout,
        socket.gaierror,  # DNS 解析錯誤
        ConnectionError,
        OSError,
        HTTPException,
        URLError,
    )
    
    # HTTP錯誤需要優先檢查狀態碼
    if isinstance(exception, HTTPError):
        # 5xx 服務器錯誤可重試，4xx 客戶端錯誤不重試
        if hasattr(exception, 'code'):
            return 500 <= exception.code < 600
        return False  # 如果沒有code屬性，不重試
    
    if isinstance(exception, retryable_exceptions):
        return True
    
    # feedparser 解析錯誤通常不值得重試
    if 'feedparser' in str(type(exception)).lower():
        return False
    
    # 默認對未知網絡相關錯誤進行重試
    error_message = str(exception).lower()
    network_keywords = ['timeout', 'connection', 'network', 'dns', 'resolve']
    return any(keyword in error_message for keyword in network_keywords)

def calculate_delay(attempt: int, config: RetryConfig) -> float:
    """
    計算重試延遲時間
    
    Args:
        attempt: 當前重試次數 (從0開始)
        config: 重試配置
        
    Returns:
        float: 延遲秒數
    """
    delay = config.initial_delay * (config.backoff_factor ** attempt)
    delay = min(delay, config.max_delay)
    
    if config.jitter:
        # 添加±25%的隨機抖動
        jitter_range = delay * 0.25
        delay += random.uniform(-jitter_range, jitter_range)
        delay = max(0.1, delay)  # 確保最小延遲
    
    return delay

def retry_on_failure(config: RetryConfig = None):
    """
    重試裝飾器
    
    Args:
        config: 重試配置，如果為None則使用默認配置
        
    Returns:
        裝飾器函數
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(config.max_retries + 1):  # +1 因為包含初始嘗試
                try:
                    return func(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    
                    # 如果這是最後一次嘗試，直接拋出異常
                    if attempt >= config.max_retries:
                        logger.error(f"{func.__name__} 達到最大重試次數 {config.max_retries}，最終失敗: {e}")
                        raise e
                    
                    # 檢查是否可重試
                    if not is_retryable_error(e):
                        logger.warning(f"{func.__name__} 遇到不可重試錯誤: {e}")
                        raise NonRetryableError(f"不可重試錯誤: {e}") from e
                    
                    # 計算延遲並等待
                    delay = calculate_delay(attempt, config)
                    logger.warning(f"{func.__name__} 第{attempt + 1}次嘗試失敗: {e}")
                    logger.info(f"等待 {delay:.2f} 秒後重試...")
                    
                    time.sleep(delay)
            
            # 理論上不應該到達這裡
            raise last_exception
        
        return wrapper
    return decorator

def retry_rss_fetch(url: str, config: RetryConfig = None) -> Union[feedparser.FeedParserDict, None]:
    """
    帶重試機制的RSS抓取函數
    
    Args:
        url: RSS URL
        config: 重試配置
        
    Returns:
        feedparser.FeedParserDict: 解析後的RSS數據，失敗返回None
    """
    if config is None:
        config = RetryConfig()
    
    @retry_on_failure(config)
    def _fetch_with_retry():
        logger.debug(f"嘗試抓取RSS: {url}")
        
        # 設置feedparser的User-Agent (如果在config中有定義)
        try:
            import config as app_config
            if hasattr(app_config, 'USER_AGENT'):
                feedparser.USER_AGENT = app_config.USER_AGENT
        except ImportError:
            pass
        
        feed = feedparser.parse(url)
        
        # 檢查是否有嚴重的解析錯誤
        if hasattr(feed, 'bozo') and feed.bozo and hasattr(feed, 'bozo_exception'):
            exception = feed.bozo_exception
            
            # 某些bozo錯誤是可以容忍的，比如編碼問題
            if isinstance(exception, (UnicodeDecodeError, UnicodeError)):
                logger.warning(f"RSS編碼問題但可繼續處理: {url} - {exception}")
                return feed
            
            # 網絡相關錯誤應該重試
            if is_retryable_error(exception):
                logger.warning(f"RSS解析遇到網絡錯誤: {url} - {exception}")
                raise exception
            
            # 其他bozo錯誤記錄但不重試
            logger.warning(f"RSS解析警告: {url} - {exception}")
        
        # 檢查是否成功獲取到entries
        if not hasattr(feed, 'entries'):
            raise RetryableError(f"RSS未包含有效entries: {url}")
        
        logger.debug(f"成功抓取RSS: {url}, entries數量: {len(feed.entries)}")
        return feed
    
    try:
        return _fetch_with_retry()
    except (NonRetryableError, Exception) as e:
        logger.error(f"RSS抓取最終失敗: {url} - {e}")
        return None

def retry_rss_fetch_with_error_details(url: str, config: RetryConfig = None) -> Tuple[Union[feedparser.FeedParserDict, None], Optional[Exception]]:
    """
    帶重試機制的RSS抓取函數，返回錯誤詳情用於智能分類
    
    Args:
        url: RSS URL
        config: 重試配置
        
    Returns:
        tuple: (feed_data, error_details) - feed_data為解析後的RSS數據，error_details為最後的錯誤詳情
    """
    if config is None:
        config = RetryConfig()
    
    last_exception = None
    
    def _fetch_with_retry_and_error_capture():
        nonlocal last_exception
        logger.debug(f"嘗試抓取RSS: {url}")
        
        # 設置feedparser的User-Agent (如果在config中有定義)
        try:
            import config as app_config
            if hasattr(app_config, 'USER_AGENT'):
                feedparser.USER_AGENT = app_config.USER_AGENT
        except ImportError:
            pass
        
        feed = feedparser.parse(url)
        
        # 檢查是否有嚴重的解析錯誤
        if hasattr(feed, 'bozo') and feed.bozo and hasattr(feed, 'bozo_exception'):
            exception = feed.bozo_exception
            last_exception = exception  # 記錄最後的異常
            
            # 某些bozo錯誤是可以容忍的，比如編碼問題
            if isinstance(exception, (UnicodeDecodeError, UnicodeError)):
                logger.warning(f"RSS編碼問題但可繼續處理: {url} - {exception}")
                return feed, exception  # 返回feed但也包含警告異常
            
            # 網絡相關錯誤應該重試
            if is_retryable_error(exception):
                logger.warning(f"RSS解析遇到網絡錯誤: {url} - {exception}")
                raise exception
            
            # 其他bozo錯誤記錄但不重試
            logger.warning(f"RSS解析警告: {url} - {exception}")
            return feed, exception  # 返回feed但包含警告異常
        
        # 檢查是否成功獲取到entries
        if not hasattr(feed, 'entries'):
            exception = RetryableError(f"RSS未包含有效entries: {url}")
            last_exception = exception
            raise exception
        
        logger.debug(f"成功抓取RSS: {url}, entries數量: {len(feed.entries)}")
        return feed, None
    
    # 手動實現重試邏輯以更好地控制錯誤詳情
    for attempt in range(config.max_retries + 1):  # +1 因為包含初始嘗試
        try:
            return _fetch_with_retry_and_error_capture()
            
        except Exception as e:
            last_exception = e
            
            # 如果這是最後一次嘗試，返回錯誤詳情
            if attempt >= config.max_retries:
                logger.error(f"RSS抓取達到最大重試次數 {config.max_retries}，最終失敗: {e}")
                return None, last_exception
            
            # 檢查是否可重試
            if not is_retryable_error(e):
                logger.warning(f"RSS抓取遇到不可重試錯誤: {e}")
                return None, e
            
            # 計算延遲並等待
            delay = calculate_delay(attempt, config)
            logger.warning(f"RSS抓取第{attempt + 1}次嘗試失敗: {e}")
            logger.info(f"等待 {delay:.2f} 秒後重試...")
            
            time.sleep(delay)
    
    # 理論上不應該到達這裡
    logger.error(f"RSS抓取最終失敗: {url} - {last_exception}")
    return None, last_exception

# 便捷函數：創建常用的重試配置
def create_aggressive_retry_config() -> RetryConfig:
    """創建激進重試配置（適用於重要的RSS源）"""
    return RetryConfig(max_retries=5, initial_delay=0.5, backoff_factor=1.5, max_delay=15)

def create_conservative_retry_config() -> RetryConfig:
    """創建保守重試配置（適用於大量RSS源）"""
    return RetryConfig(max_retries=2, initial_delay=2.0, backoff_factor=2.0, max_delay=10)

def create_default_retry_config() -> RetryConfig:
    """創建默認重試配置"""
    return RetryConfig()