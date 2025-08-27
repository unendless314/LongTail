#!/usr/bin/env python3
"""
RSS 監控系統 - 主抓取程序（修正版）
根據 MVP_SPEC.md 實現核心 RSS 抓取和關鍵字檢測功能
"""

import sqlite3
import feedparser
import time
import re
import logging
import socket
import os
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Optional, Any, Union
from bs4 import BeautifulSoup
from logging.handlers import RotatingFileHandler
import config
import health_utils
import analysis
import html_utils
from retry_utils import RetryConfig, retry_rss_fetch
from etag_utils import ETagManager, fetch_rss_with_etag, print_etag_statistics
from dedup_utils import ContentDeduplicator, print_deduplication_report
from db import get_db_connection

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
        
        # 初始化內容去重器
        if config.DEDUP_ENABLED:
            self.deduplicator = ContentDeduplicator(self.db_path)
            logger.info("🔍 內容去重機制已啟用")
        else:
            self.deduplicator = None
            logger.info("❌ 內容去重機制已禁用")
            
        logger.info("🚀 RSS 監控系統啟動")
    
    def get_sources(self) -> List[Tuple[int, str, str]]:
        """獲取所有 RSS 源"""
        with get_db_connection(self.db_path) as conn:
            cursor = conn.cursor()
            # 嘗試過濾被禁用的源（若無該欄位則回退）
            try:
                cursor.execute('SELECT id, title, url FROM sources WHERE COALESCE(disabled, 0) = 0 ORDER BY id')
                sources = cursor.fetchall()
            except sqlite3.OperationalError:
                cursor.execute('SELECT id, title, url FROM sources ORDER BY id')
                sources = cursor.fetchall()
            return sources
    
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
        
        注意：此方法現在是統一fetch_feed方法的包裝器。
        """
        return self.fetch_feed(url, source_id, include_error_details=True)
    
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
        """保存文章到數據庫（支援內容去重）"""
        # 準備文章數據
        title = entry.get('title', 'No Title')
        link = entry.get('link', '')
        summary = entry.get('summary', entry.get('description', ''))
        
        # 處理發布時間
        published = None
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            published = datetime(*entry.published_parsed[:6]).isoformat()
        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            published = datetime(*entry.updated_parsed[:6]).isoformat()
        
        # 清理HTML內容（只執行一次，複用結果）
        clean_content = self.clean_html_content(summary)
        
        # 使用去重器保存文章
        if config.DEDUP_ENABLED and self.deduplicator:
            
            success, article_id, status = self.deduplicator.save_article_with_dedup_info(
                conn=conn,
                source_id=source_id,
                title=title,
                url=link,
                content=clean_content,
                published=published,
                entry=entry
            )
            
            if not success:
                logger.debug(f"跳過文章 ({status}): {title[:50]}...")
                return False
                
            logger.debug(f"保存文章 ({status}): {title[:50]}...")
            
        else:
            # 傳統保存方式
            cursor = conn.cursor()
            
            try:
                # 插入文章
                cursor.execute('''
                    INSERT OR IGNORE INTO articles 
                    (source_id, title, url, content, published) 
                    VALUES (?, ?, ?, ?, ?)
                ''', (source_id, title, link, clean_content, published))
                
                if cursor.rowcount > 0:
                    article_id = cursor.lastrowid
                    logger.debug(f"新文章保存: {title[:50]}...")
                else:
                    logger.debug(f"文章已存在: {title[:50]}...")
                    return False
                    
            except sqlite3.IntegrityError:
                logger.debug(f"文章已存在: {title[:50]}...")
                return False
            except Exception as e:
                logger.error(f"保存文章失敗: {e}")
                return False
        
        # 檢測關鍵字 - 使用已清理的內容
        
        # Debug 日誌：記錄 HTML 清洗效果（僅在 DEBUG 模式下）
        if logger.isEnabledFor(logging.DEBUG):
            if summary and '<' in summary and len(summary) != len(clean_content):
                logger.debug(f"HTML清洗效果 - 標題: {title[:50]}...")
                logger.debug(f"  原始長度: {len(summary)} -> 清洗後: {len(clean_content)}")
                logger.debug(f"  清洗後內容: {clean_content[:200]}...")
        
        matched_keywords, confidence = self.detect_keywords(title, clean_content)
        
        if matched_keywords:
            # 黑名單過濾（最簡實作）
            try:
                categories_text = ''
                tags = getattr(entry, 'tags', None)
                if tags:
                    try:
                        categories_text = ' '.join([
                            (t.get('term') if isinstance(t, dict) else getattr(t, 'term', '')) or ''
                            for t in tags
                        ])
                    except Exception:
                        categories_text = ''
                neg_hits = self.check_negative_keywords(title, clean_content, categories_text)
            except Exception:
                neg_hits = []

            if neg_hits:
                logger.info(f"🧹 排除噪音: 命中負面詞 {', '.join(neg_hits)} - {title[:50]}...")
                return True  # 文章已處理（已寫入/或因去重略過），僅不記錄為潛在項目

            # 提取項目名 - 也使用清理後的文字
            project_name = self.extract_project_name(title, clean_content)
            
            if config.DRY_RUN:
                logger.info(f"🧪 DRY_RUN: 發現潛在項目 [{confidence}]: {project_name or 'Unknown'} - {title[:50]}... (keywords: {', '.join(matched_keywords)})")
            else:
                # 保存潛在項目
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO potential_projects 
                    (article_id, project_name, keywords_matched, confidence) 
                    VALUES (?, ?, ?, ?)
                ''', (article_id, project_name, ', '.join(matched_keywords), confidence))
                
                logger.info(f"🎯 發現潛在項目 [{confidence}]: {project_name or 'Unknown'} - {title[:50]}...")
            
        return True
    
    def update_source_check_time(self, conn: sqlite3.Connection, source_id: int) -> None:
        """更新源的最後檢查時間"""
        if config.DRY_RUN:
            return
            
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE sources SET last_checked = ? WHERE id = ?',
            (datetime.now(timezone.utc).isoformat(), source_id)
        )
        conn.commit()
    
    def clean_html_content(self, html_content: str) -> str:
        """包裝 html_utils.clean_html_content 以維持既有 API。"""
        return html_utils.clean_html_content(html_content)
    
    def process_source(self, conn: sqlite3.Connection, source_id: int, title: str, url: str) -> Tuple[int, str, Optional[Exception]]:
        """處理單個 RSS 源。返回 (new_articles:int, status:str, error_details)。"""
        logger.info(f"📡 處理源: {title}")
        
        feed, error_details = self.fetch_feed_with_error_info(url, source_id)
        
        if feed is None:
            # None可能表示304 Not Modified（ETag優化）或真正的錯誤
            if config.ETAG_ENABLED and self.etag_manager:
                # 檢查是否是304情況
                etag_info = self.etag_manager.get_source_etag_info(source_id)
                if etag_info.get('fetch_status') == 'not_modified':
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
                # 最終統計 - 使用現有連接
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM articles')
                total_articles = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM potential_projects')
                total_projects = cursor.fetchone()[0]
                
                cursor.execute('''
                    SELECT confidence, COUNT(*) 
                    FROM potential_projects 
                    GROUP BY confidence 
                    ORDER BY 
                        CASE confidence 
                            WHEN 'high' THEN 1 
                            WHEN 'medium' THEN 2 
                            WHEN 'low' THEN 3 
                        END
                ''')
                confidence_stats = cursor.fetchall()
                
                logger.info(f"\n🏁 抓取完成！")
                logger.info(f"📈 統計結果:")
                logger.info(f"  處理源: {processed_sources}/{total_sources}")
                logger.info(f"  總文章: {total_articles}")
                logger.info(f"  新增文章: {total_new_articles}")
                logger.info(f"  潛在項目: {total_projects}")
                
                for confidence, count in confidence_stats:
                    logger.info(f"  {confidence} 置信度: {count}")
                
                # 顯示ETag統計
                if config.ETAG_ENABLED and self.etag_manager:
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
