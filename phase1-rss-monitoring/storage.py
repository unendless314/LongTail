#!/usr/bin/env python3
"""
Storage 模組
負責統一處理文章保存、去重整合、潛在項目寫入和源狀態更新
"""

import sqlite3
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple, List
import config
import analysis
import html_utils
from dedup_utils import ContentDeduplicator

logger = logging.getLogger(__name__)


class ArticleStorage:
    """文章存儲管理器：整合去重、分析和持久化邏輯"""
    
    def __init__(self, db_path: str, deduplicator: Optional[ContentDeduplicator] = None) -> None:
        self.db_path = db_path
        self.deduplicator = deduplicator
        logger.info("📁 文章存儲管理器已初始化")
    
    def save_article(self, conn: sqlite3.Connection, source_id: int, entry: Dict[str, Any]) -> bool:
        """
        保存文章到數據庫（支援內容去重和潛在項目檢測）
        
        Args:
            conn: 數據庫連接
            source_id: RSS源ID
            entry: feedparser entry物件
            
        Returns:
            bool: 是否成功處理文章（包括去重跳過的情況）
        """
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
        clean_content = html_utils.clean_html_content(summary)
        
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
        self._process_potential_project(conn, article_id, title, clean_content, summary, entry)
        
        return True
    
    def _process_potential_project(self, conn: sqlite3.Connection, article_id: int, title: str, 
                                 clean_content: str, original_summary: str, entry: Dict[str, Any]) -> None:
        """
        處理潛在項目檢測和保存
        
        Args:
            conn: 數據庫連接
            article_id: 文章ID
            title: 文章標題
            clean_content: 清理後的內容
            original_summary: 原始內容（用於調試）
            entry: feedparser entry物件
        """
        # Debug 日誌：記錄 HTML 清洗效果（僅在 DEBUG 模式下）
        if logger.isEnabledFor(logging.DEBUG):
            if original_summary and '<' in original_summary and len(original_summary) != len(clean_content):
                logger.debug(f"HTML清洗效果 - 標題: {title[:50]}...")
                logger.debug(f"  原始長度: {len(original_summary)} -> 清洗後: {len(clean_content)}")
                logger.debug(f"  清洗後內容: {clean_content[:200]}...")
        
        matched_keywords, confidence = analysis.detect_keywords(title, clean_content)
        
        if matched_keywords:
            # 黑名單過濾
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
                neg_hits = analysis.check_negative_keywords(title, clean_content, categories_text)
            except Exception:
                neg_hits = []

            if neg_hits:
                logger.info(f"🧹 排除噪音: 命中負面詞 {', '.join(neg_hits)} - {title[:50]}...")
                return  # 跳過保存為潛在項目

            # 提取項目名
            project_name = analysis.extract_project_name(title, clean_content)
            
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
    
    def update_source_check_time(self, conn: sqlite3.Connection, source_id: int) -> None:
        """
        更新源的最後檢查時間
        
        Args:
            conn: 數據庫連接
            source_id: 源ID
        """
        if config.DRY_RUN:
            return
            
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE sources SET last_checked = ? WHERE id = ?',
            (datetime.now(timezone.utc).isoformat(), source_id)
        )
        conn.commit()
    
    def get_sources(self, conn: sqlite3.Connection) -> List[Tuple[int, str, str]]:
        """
        獲取所有 RSS 源
        
        Args:
            conn: 數據庫連接
            
        Returns:
            List[Tuple[int, str, str]]: [(source_id, title, url), ...]
        """
        cursor = conn.cursor()
        # 嘗試過濾被禁用的源（若無該欄位則回退）
        try:
            cursor.execute('SELECT id, title, url FROM sources WHERE COALESCE(disabled, 0) = 0 ORDER BY id')
            sources = cursor.fetchall()
        except sqlite3.OperationalError:
            cursor.execute('SELECT id, title, url FROM sources ORDER BY id')
            sources = cursor.fetchall()
        return sources
    
    def get_statistics(self, conn: sqlite3.Connection) -> Dict[str, Any]:
        """
        獲取系統統計信息
        
        Args:
            conn: 數據庫連接
            
        Returns:
            Dict[str, Any]: 包含文章數、項目數和置信度統計的字典
        """
        cursor = conn.cursor()
        
        # 總文章數
        cursor.execute('SELECT COUNT(*) FROM articles')
        total_articles = cursor.fetchone()[0]
        
        # 潛在項目數
        cursor.execute('SELECT COUNT(*) FROM potential_projects')
        total_projects = cursor.fetchone()[0]
        
        # 置信度統計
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
        
        return {
            'total_articles': total_articles,
            'total_projects': total_projects,
            'confidence_stats': confidence_stats
        }