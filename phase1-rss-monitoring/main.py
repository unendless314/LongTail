#!/usr/bin/env python3
"""
RSS 監控系統 - 主抓取程序（修正版）
根據 MVP_SPEC.md 實現核心 RSS 抓取和關鍵字檢測功能
"""

import sqlite3  # Type annotations only
import time
import logging
import socket
import os
from typing import List, Dict, Tuple, Optional, Any, Union
from logging.handlers import RotatingFileHandler
import config
import health_utils
import analysis
import html_utils
from etag_utils import print_etag_statistics
from dedup_utils import ContentDeduplicator, print_deduplication_report
from db import get_db_connection
from fetcher import RSSFetcher
from storage import ArticleStorage

# 設置全域超時
socket.setdefaulttimeout(config.RSS_TIMEOUT)

# 設置日誌
if config.ENABLE_LOGGING:
    # 確保 logs 目錄存在
    os.makedirs('logs', exist_ok=True)
    
    # 配置日誌處理器
    handlers = [
        RotatingFileHandler('logs/rss_monitor.log', maxBytes=10*1024*1024, backupCount=3),
        logging.StreamHandler()
    ]
    
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
else:
    logging.basicConfig(level=logging.CRITICAL)

logger = logging.getLogger(__name__)

class RSSMonitor:
    def __init__(self) -> None:
        self.db_path = config.DB_PATH
        
        # 初始化RSS抓取器（整合ETag、重試機制）
        self.fetcher = RSSFetcher(self.db_path)
        
        # 初始化內容去重器
        if config.DEDUP_ENABLED:
            self.deduplicator = ContentDeduplicator(self.db_path)
            logger.info("🔍 內容去重機制已啟用")
        else:
            self.deduplicator = None
            logger.info("❌ 內容去重機制已禁用")
        
        # 初始化存儲管理器
        self.storage = ArticleStorage(self.db_path, self.deduplicator)
            
        logger.info("🚀 RSS 監控系統啟動")
    
    def get_sources(self) -> List[Tuple[int, str, str]]:
        """
        獲取所有 RSS 源（委派至 storage 模組，保持向後兼容）
        
        Returns:
            List[Tuple[int, str, str]]: [(source_id, title, url), ...]
        """
        with get_db_connection(self.db_path) as conn:
            return self.storage.get_sources(conn)
    
    def fetch_feed(self, url: str, source_id: Optional[int] = None, include_error_details: bool = False) -> Union[Any, Tuple[Any, Optional[Exception]]]:
        """
        統一的RSS抓取方法（委派至 fetcher 模組，保持向後兼容）
        
        Args:
            url: RSS源URL
            source_id: 源ID（用於ETag）
            include_error_details: 是否返回錯誤詳情
            
        Returns:
            如果include_error_details=False: 返回feed或None
            如果include_error_details=True: 返回(feed, error_details)元組
        """
        return self.fetcher.fetch_feed(url, source_id, include_error_details)
    
    def fetch_feed_with_error_info(self, url: str, source_id: Optional[int] = None) -> Tuple[Any, Optional[Exception]]:
        """
        抓取RSS並返回錯誤詳情用於智能分類（委派至 fetcher 模組，保持向後兼容）
        返回 (feed, error_details) 元組。
        """
        return self.fetcher.fetch_feed_with_error_info(url, source_id)
    
    def extract_project_name(self, title: str, content: str) -> Optional[str]:
        """從標題和內容中提取項目名稱（委派至 analysis 模組）"""
        name = analysis.extract_project_name(title, content)
        if name:
            logger.debug(f"項目名提取: {name}")
        return name
    
    # 保留方法名稱以維護相容性（委派至 analysis 模組）
    def _is_valid_project_name(self, name: str, name_upper: str, match_type: Optional[str] = None) -> bool:
        return analysis._is_valid_project_name(name, name_upper, match_type)
    
    def _validate_context(self, text: str, name: str, match_type: str) -> bool:
        return analysis._validate_context(text, name, match_type)
    
    def _calculate_name_quality_score(self, name: str, match_type: str) -> int:
        return analysis._calculate_name_quality_score(name, match_type)
    
    def detect_keywords(self, title: str, content: str) -> Tuple[List[str], str]:
        """委派至 analysis 模組，維持原方法名稱以相容測試。"""
        return analysis.detect_keywords(title, content)

    def check_negative_keywords(self, title: str, content: str, categories_text: Optional[str] = None) -> List[str]:
        return analysis.check_negative_keywords(title, content, categories_text)
    
    def save_article(self, conn: sqlite3.Connection, source_id: int, entry: Dict[str, Any]) -> bool:
        """
        保存文章到數據庫（委派至 storage 模組，保持向後兼容）
        
        Args:
            conn: 數據庫連接
            source_id: RSS源ID
            entry: feedparser entry物件
            
        Returns:
            bool: 是否成功處理文章
        """
        return self.storage.save_article(conn, source_id, entry)
    
    def update_source_check_time(self, conn: sqlite3.Connection, source_id: int) -> None:
        """
        更新源的最後檢查時間（委派至 storage 模組，保持向後兼容）
        
        Args:
            conn: 數據庫連接
            source_id: 源ID
        """
        self.storage.update_source_check_time(conn, source_id)
    
    def clean_html_content(self, html_content: str) -> str:
        """包裝 html_utils.clean_html_content 以維持既有 API。"""
        return html_utils.clean_html_content(html_content)
    
    def process_source(self, conn: sqlite3.Connection, source_id: int, title: str, url: str) -> Tuple[int, str, Optional[Exception]]:
        """處理單個 RSS 源。返回 (new_articles:int, status:str, error_details)。"""
        logger.info(f"📡 處理源: {title}")
        
        feed, error_details = self.fetcher.fetch_feed_with_error_info(url, source_id)
        
        if feed is None:
            # None可能表示304 Not Modified（ETag優化）或真正的錯誤
            if self.fetcher.is_feed_not_modified(source_id):
                logger.debug(f"📦 源未修改，跳過處理: {title}")
                return 0, 'not_modified', None
            
            logger.warning(f"源無效或無法訪問: {url}")
            self.update_source_check_time(conn, source_id)
            return 0, 'error', error_details
        
        if not hasattr(feed, 'entries'):
            logger.warning(f"源無文章: {url}")
            self.update_source_check_time(conn, source_id)
            return 0, 'no_new', None
        
        new_articles = 0
        entries = feed.entries[:config.MAX_ARTICLES_PER_SOURCE]
        
        for entry in entries:
            if self.save_article(conn, source_id, entry):
                new_articles += 1
        
        self.update_source_check_time(conn, source_id)
        
        if new_articles > 0:
            logger.info(f"✅ {title}: 新增 {new_articles} 篇文章")
            return new_articles, 'success', None
        else:
            logger.debug(f"ℹ️  {title}: 無新文章")
            return 0, 'no_new', None
    
    def run(self) -> None:
        """運行 RSS 監控"""
        sources = self.get_sources()
        total_sources = len(sources)
        total_new_articles = 0
        processed_sources = 0
        
        logger.info(f"🎯 開始處理 {total_sources} 個 RSS 源")
        # 健康日誌表初始化 + 記錄本次運行
        try:
            # 可透過環境變數關閉運行時DDL（HEALTH_SCHEMA_BOOTSTRAP=0）
            if os.environ.get('HEALTH_SCHEMA_BOOTSTRAP', '1').lower() not in ('0', 'false'):
                health_utils.ensure_health_schema(self.db_path)
            run_id = health_utils.begin_run(total_sources, self.db_path)
        except Exception:
            run_id = None
        
        # 使用統一的數據庫連接管理
        with get_db_connection(self.db_path) as conn:
            try:
                for source_id, title, url in sources:
                    try:
                        new_articles, status, error_details = self.process_source(conn, source_id, title, url)
                        total_new_articles += new_articles
                        # 記錄單源結果（包含錯誤詳情用於智能分類）
                        if run_id is not None:
                            try:
                                health_utils.record_fetch_result(run_id, source_id, status, new_articles, self.db_path, error_details)
                            except Exception:
                                pass
                        processed_sources += 1
                        
                        # 進度報告（包含ETag統計）
                        if processed_sources % 50 == 0:
                            progress = (processed_sources / total_sources) * 100
                            logger.info(f"📊 進度: {processed_sources}/{total_sources} ({progress:.1f}%) - 新文章: {total_new_articles}")
                            
                            # 每100個源輸出一次ETag統計
                            if config.ETAG_ENABLED and processed_sources % config.ETAG_STATS_INTERVAL == 0:
                                from etag_utils import get_etag_statistics
                                etag_stats = get_etag_statistics()
                                if etag_stats.get('total_requests_saved', 0) > 0:
                                    logger.info(f"📦 ETag效果: 節省 {etag_stats['total_requests_saved']} 次請求，{etag_stats['bandwidth_saved_mb']:.1f}MB 帶寬")
                            
                            # 輸出去重統計
                            if config.DEDUP_ENABLED and self.deduplicator and processed_sources % config.DEDUP_LOG_INTERVAL == 0:
                                dedup_stats = self.deduplicator.get_stats()
                                if dedup_stats['total_checked'] > 0:
                                    total_dupes = dedup_stats['url_duplicates'] + dedup_stats['guid_duplicates'] + dedup_stats['content_duplicates']
                                    logger.info(f"🔍 去重效果: 檢查 {dedup_stats['total_checked']} 篇，跳過重複 {total_dupes} 篇，去重率 {dedup_stats['duplication_rate']*100:.1f}%")
                        
                        # 休眠避免過於頻繁請求
                        if config.SLEEP_BETWEEN_SOURCES > 0:
                            time.sleep(config.SLEEP_BETWEEN_SOURCES)
                            
                    except KeyboardInterrupt:
                        logger.info("用戶中斷，正在退出...")
                        break
                    except Exception as e:
                        logger.error(f"處理源時發生錯誤 {title}: {e}")
                        continue
            finally:
                # 最終統計 - 委派至 storage 模組
                stats = self.storage.get_statistics(conn)
                
                logger.info(f"\n🏁 抓取完成！")
                logger.info(f"📈 統計結果:")
                logger.info(f"  處理源: {processed_sources}/{total_sources}")
                logger.info(f"  總文章: {stats['total_articles']}")
                logger.info(f"  新增文章: {total_new_articles}")
                logger.info(f"  潛在項目: {stats['total_projects']}")
                
                for confidence, count in stats['confidence_stats']:
                    logger.info(f"  {confidence} 置信度: {count}")
                
                # 顯示ETag統計
                if config.ETAG_ENABLED and self.fetcher.etag_manager:
                    logger.info("\n📦 ETag優化統計:")
                    print_etag_statistics()
                
                # 顯示去重統計
                if config.DEDUP_ENABLED and self.deduplicator:
                    logger.info("\n🔍 內容去重統計:")
                    print_deduplication_report()
                    
                    # 顯示本次運行的去重效果
                    dedup_stats = self.deduplicator.get_stats()
                    if dedup_stats['total_checked'] > 0:
                        logger.info("本次運行去重效果:")
                        logger.info(f"  檢查文章: {dedup_stats['total_checked']} 篇")
                        logger.info(f"  URL重複: {dedup_stats['url_duplicates']} 篇")
                        logger.info(f"  GUID重複: {dedup_stats['guid_duplicates']} 篇")
                        logger.info(f"  內容重複: {dedup_stats['content_duplicates']} 篇")
                        logger.info(f"  去重率: {dedup_stats['duplication_rate']*100:.1f}%")
                        logger.info(f"  新增文章: {dedup_stats['unique_articles']} 篇")
        
        # 完成本次運行
        if 'run_id' in locals() and run_id is not None:
            try:
                health_utils.finish_run(run_id, self.db_path)
            except Exception:
                pass

def main() -> None:
    """主函數"""
    if config.DRY_RUN:
        logger.info("🧪 DRY RUN 模式 - 不會寫入數據庫")
    
    monitor = RSSMonitor()
    monitor.run()

if __name__ == "__main__":
    main()
