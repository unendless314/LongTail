#!/usr/bin/env python3
"""
RSS Fetcher 模組
負責統一處理RSS抓取、ETag條件抓取、重試機制和錯誤詳情收集
"""

import feedparser
import logging
from typing import Optional, Any, Union, Tuple
import config
from retry_utils import RetryConfig, retry_rss_fetch
from etag_utils import ETagManager, fetch_rss_with_etag

logger = logging.getLogger(__name__)


class RSSFetcher:
    """RSS抓取器：整合ETag、重試機制和錯誤詳情"""
    
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        
        # 初始化重試配置
        if config.RETRY_ENABLED:
            self.retry_config = RetryConfig(
                max_retries=config.RETRY_MAX_ATTEMPTS,
                initial_delay=config.RETRY_INITIAL_DELAY,
                backoff_factor=config.RETRY_BACKOFF_FACTOR,
                max_delay=config.RETRY_MAX_DELAY,
                jitter=config.RETRY_JITTER
            )
            logger.info(f"🔄 重試機制已啟用: 最大重試{config.RETRY_MAX_ATTEMPTS}次")
        else:
            self.retry_config = None
            logger.info("❌ 重試機制已禁用")
        
        # 初始化ETag管理器
        if config.ETAG_ENABLED:
            self.etag_manager = ETagManager(self.db_path)
            logger.info("📦 ETag條件抓取已啟用")
        else:
            self.etag_manager = None
            logger.info("❌ ETag條件抓取已禁用")
    
    def fetch_feed(self, url: str, source_id: Optional[int] = None, include_error_details: bool = False) -> Union[Any, Tuple[Any, Optional[Exception]]]:
        """
        統一的RSS抓取方法（支援ETag條件抓取、重試機制和錯誤詳情）
        
        Args:
            url: RSS源URL
            source_id: 源ID（用於ETag）
            include_error_details: 是否返回錯誤詳情
            
        Returns:
            如果include_error_details=False: 返回feed或None
            如果include_error_details=True: 返回(feed, error_details)元組
        """
        error_details = None
        feed = None
        
        # 優先使用ETag條件抓取
        if config.ETAG_ENABLED and self.etag_manager and source_id:
            result = fetch_rss_with_etag(
                url=url, 
                source_id=source_id,
                retry_config=self.retry_config,
                etag_manager=self.etag_manager
            )
            
            if result.status_code == 304:
                # 304 Not Modified - 內容未變更
                feed = None
                # 直接返回，不需要進一步處理
                if include_error_details:
                    return None, None
                else:
                    return None
            elif result.feed_data:
                feed = result.feed_data
                # ETag成功，直接返回
                if include_error_details:
                    return feed, None
                else:
                    return feed
            else:
                # ETag抓取失敗，記錄錯誤詳情並回退到傳統方式
                error_details = result.error_details
                logger.warning(f"ETag抓取失敗，回退到傳統方式: {url}")
                # 繼續到傳統方式
        
        # 使用傳統抓取方式（如果ETag未啟用或失敗）
        if feed is None:
            if config.RETRY_ENABLED and self.retry_config:
                # 使用帶錯誤詳情的重試機制
                if include_error_details:
                    from retry_utils import retry_rss_fetch_with_error_details
                    feed, retry_error = retry_rss_fetch_with_error_details(url, self.retry_config)
                    if retry_error and not error_details:
                        error_details = retry_error
                else:
                    feed = retry_rss_fetch(url, self.retry_config)
            else:
                # 原始的非重試實現
                try:
                    logger.debug(f"正在抓取: {url}")
                    
                    # 設置 User-Agent
                    feedparser.USER_AGENT = config.USER_AGENT
                    
                    # 抓取 RSS
                    feed = feedparser.parse(url)
                    
                    if feed.bozo:
                        logger.warning(f"RSS 解析警告 {url}: {feed.bozo_exception}")
                        # bozo_exception可能包含有用的錯誤信息
                        if include_error_details and hasattr(feed, 'bozo_exception') and feed.bozo_exception:
                            error_details = feed.bozo_exception
                    
                except Exception as e:
                    logger.error(f"抓取失敗 {url}: {e}")
                    feed = None
                    if include_error_details:
                        error_details = e
        
        # 根據參數返回不同格式的結果
        if include_error_details:
            return feed, error_details
        else:
            return feed
    
    def fetch_feed_with_error_info(self, url: str, source_id: Optional[int] = None) -> Tuple[Any, Optional[Exception]]:
        """
        抓取RSS並返回錯誤詳情用於智能分類。
        返回 (feed, error_details) 元組。
        
        注意：此方法是統一fetch_feed方法的包裝器。
        """
        return self.fetch_feed(url, source_id, include_error_details=True)
    
    def is_feed_not_modified(self, source_id: int) -> bool:
        """
        檢查指定源是否因 ETag 304 Not Modified 而跳過
        
        Args:
            source_id: 源ID
            
        Returns:
            True 如果是304情況，False 否則
        """
        if not (config.ETAG_ENABLED and self.etag_manager):
            return False
            
        etag_info = self.etag_manager.get_source_etag_info(source_id)
        return etag_info.get('fetch_status') == 'not_modified'