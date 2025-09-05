#!/usr/bin/env python3
"""
篩選器資料庫管理器

負責處理 Stage1 篩選器的所有資料庫操作，包括：
- 更新文章處理狀態
- 獲取篩選統計資料
- 資料庫連接管理

從 Stage1Filter 提取出的資料庫操作邏輯。
"""

import sqlite3
from utils.db import connect_db
import logging
from typing import Dict, List
from pathlib import Path

logger = logging.getLogger(__name__)


class FilterDatabaseManager:
    """篩選器資料庫管理器"""
    
    def __init__(self, db_path: str):
        """
        初始化資料庫管理器
        
        Args:
            db_path: 資料庫檔案路徑
        """
        self.db_path = db_path
        
        # 驗證資料庫檔案存在 (支援 :memory: 測試資料庫)
        if db_path != ":memory:" and not Path(db_path).exists():
            raise FileNotFoundError(f"資料庫檔案不存在: {db_path}")
    
    def update_article_status(self, results: List[Dict]) -> bool:
        """
        更新文章的階段1處理狀態
        
        Args:
            results: 篩選結果清單，每個結果包含：
                - article_id: 文章ID
                - stage1_result: 篩選結果 (relevant/irrelevant/uncertain)
                - stage1_confidence: 信心度 (high/medium/low)
                - processed_at: 處理時間
                
        Returns:
            bool: 更新是否成功
        """
        if not results:
            logger.debug("沒有結果需要更新")
            return True
        
        try:
            with connect_db(self.db_path) as conn:
                # 批次更新 articles_index
                update_count = 0
                for result in results:
                    cursor = conn.execute("""
                        UPDATE articles_index 
                        SET stage1_processed = 1,
                            stage1_result = ?,
                            stage1_confidence = ?,
                            stage1_processed_at = ?
                        WHERE id = ?
                    """, (
                        result['stage1_result'],
                        result['stage1_confidence'],
                        result['processed_at'],
                        result['article_id']
                    ))
                    update_count += cursor.rowcount
                
                conn.commit()
                logger.info(f"更新 {update_count} 篇文章的處理狀態")
                return True
                
        except Exception as e:
            logger.error(f"更新文章狀態失敗: {e}")
            return False
    
    def get_filter_statistics(self) -> Dict:
        """
        獲取篩選統計資料
        
        Returns:
            Dict: 包含各種統計資料：
                - total_articles: 總文章數
                - processed_articles: 已處理文章數
                - pending_articles: 待處理文章數
                - result_distribution: 結果分佈 (relevant/irrelevant/uncertain)
                - confidence_distribution: 信心度分佈 (high/medium/low)
                - relevant_count: 相關文章數
                - relevant_rate: 相關文章比例
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 基本統計
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_articles,
                        SUM(CASE WHEN stage1_processed = 1 THEN 1 ELSE 0 END) as processed,
                        SUM(CASE WHEN stage1_processed = 0 OR stage1_processed IS NULL THEN 1 ELSE 0 END) as pending
                    FROM articles_index
                """)
                basic_stats = cursor.fetchone()
                
                # 結果分佈
                cursor = conn.execute("""
                    SELECT stage1_result, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_result IS NOT NULL
                    GROUP BY stage1_result
                """)
                result_distribution = {row['stage1_result']: row['count'] for row in cursor.fetchall()}
                
                # 信心度分佈
                cursor = conn.execute("""
                    SELECT stage1_confidence, COUNT(*) as count
                    FROM articles_index 
                    WHERE stage1_processed = 1 AND stage1_confidence IS NOT NULL
                    GROUP BY stage1_confidence
                """)
                confidence_distribution = {row['stage1_confidence']: row['count'] for row in cursor.fetchall()}
                
                return {
                    'total_articles': basic_stats['total_articles'],
                    'processed_articles': basic_stats['processed'],
                    'pending_articles': basic_stats['pending'],
                    'result_distribution': result_distribution,
                    'confidence_distribution': confidence_distribution,
                    'relevant_count': result_distribution.get('relevant', 0),
                    'relevant_rate': result_distribution.get('relevant', 0) / max(basic_stats['processed'], 1)
                }
                
        except Exception as e:
            logger.error(f"獲取篩選統計失敗: {e}")
            return {
                'total_articles': 0,
                'processed_articles': 0,
                'pending_articles': 0,
                'result_distribution': {},
                'confidence_distribution': {},
                'relevant_count': 0,
                'relevant_rate': 0.0,
                'error': str(e)
            }
    
    def get_processing_progress(self) -> Dict:
        """
        獲取處理進度簡要資訊
        
        Returns:
            Dict: 處理進度資訊
        """
        try:
            with connect_db(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN stage1_processed = 1 THEN 1 ELSE 0 END) as completed,
                        SUM(CASE WHEN stage1_result = 'relevant' THEN 1 ELSE 0 END) as relevant
                    FROM articles_index
                """)
                row = cursor.fetchone()
                
                total = row[0] if row[0] else 0
                completed = row[1] if row[1] else 0
                relevant = row[2] if row[2] else 0
                
                return {
                    'total_articles': total,
                    'completed_articles': completed,
                    'pending_articles': total - completed,
                    'relevant_articles': relevant,
                    'completion_rate': completed / total if total > 0 else 0,
                    'relevance_rate': relevant / completed if completed > 0 else 0
                }
                
        except Exception as e:
            logger.error(f"獲取處理進度失敗: {e}")
            return {
                'total_articles': 0,
                'completed_articles': 0,
                'pending_articles': 0,
                'relevant_articles': 0,
                'completion_rate': 0.0,
                'relevance_rate': 0.0,
                'error': str(e)
            }
    
    def validate_database_schema(self) -> bool:
        """
        驗證資料庫架構是否正確
        
        Returns:
            bool: 架構是否有效
        """
        try:
            with connect_db(self.db_path) as conn:
                # 檢查必要的表和欄位
                cursor = conn.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name='articles_index'
                """)
                
                if not cursor.fetchone():
                    logger.error("articles_index 表不存在")
                    return False
                
                # 檢查必要欄位
                cursor = conn.execute("PRAGMA table_info(articles_index)")
                columns = {row[1] for row in cursor.fetchall()}
                
                required_columns = {
                    'id', 'stage1_processed', 'stage1_result', 
                    'stage1_confidence', 'stage1_processed_at'
                }
                
                missing_columns = required_columns - columns
                if missing_columns:
                    logger.error(f"缺少必要欄位: {missing_columns}")
                    return False
                
                return True
                
        except Exception as e:
            logger.error(f"資料庫架構驗證失敗: {e}")
            return False
