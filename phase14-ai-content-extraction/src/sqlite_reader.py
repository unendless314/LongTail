"""
Phase 14 SQLiteReader (Copied from Phase 11)
從 Phase 8 資料庫讀取 URL 記錄，供 AI 內容抓取使用

TODO: 需要修改的項目
- [ ] 更新 import 路徑: from src.models import URLRecord → from .models import URLRecord
- [ ] 創建簡化版的 URLRecord 模型（只保留必要欄位）
- [ ] 檢查所有方法是否適用於 Phase 14 需求
- [ ] 更新註釋和文檔說明
"""

import sqlite3
import logging
import os
from typing import Optional, List, Any
from datetime import datetime
from pathlib import Path

# TODO: 修改 import 路徑 - 需要先創建 Phase 14 的 models.py
from src.models import URLRecord


# Register explicit adapters/converters to avoid deprecated defaults (Python 3.12+)
def _adapt_datetime(dt: datetime) -> str:
    # Store as ISO 8601 string with space separator for SQLite readability
    return dt.isoformat(sep=" ")


def _convert_timestamp(val: bytes) -> datetime:
    # Parse ISO 8601 strings back to datetime
    s = val.decode()
    # Support potential Z suffix by normalizing
    s = s.replace('Z', '+00:00')
    return datetime.fromisoformat(s)


sqlite3.register_adapter(datetime, _adapt_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_timestamp)


class SQLiteReader:
    """SQLite 數據庫讀取器 - Phase 11 版本，專用於讀取 Phase 8 URL 記錄"""
    
    def __init__(self, db_path: Optional[str] = None, *, read_only: bool = True):
        """
        初始化 SQLite 讀取器
        
        Args:
            db_path: 數據庫路徑，None 時使用環境變數 DB_PATH
            read_only: 是否以只讀模式開啟
        """
        self.db_path = db_path or os.getenv('DB_PATH')
        if not self.db_path:
            raise ValueError("Database path not provided. Set DB_PATH environment variable or pass db_path parameter.")
        
        self.read_only = read_only
        self._connection = None
        self._logger = logging.getLogger('phase11.sqlite_reader')
    
    def __enter__(self):
        """上下文管理器入口：建立數據庫連接"""
        if self._connection is not None:
            return self
            
        # 驗證數據庫文件存在
        if not Path(self.db_path).exists():
            raise ValueError(f"Database not found at: {self.db_path}")
        
        try:
            # Open database (read-only by default) using URI to prevent accidental writes
            if self.read_only:
                db_uri = f"file:{Path(self.db_path).resolve()}?mode=ro"
                self._connection = sqlite3.connect(
                    db_uri,
                    uri=True,
                    check_same_thread=False,
                    detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                )
            else:
                self._connection = sqlite3.connect(
                    self.db_path,
                    check_same_thread=False,
                    detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                )
            self._connection.row_factory = sqlite3.Row
            
            # 驗證表結構
            self._validate_schema()
            
            self._logger.debug(f"Connected to database: {self.db_path}")
            
        except sqlite3.Error as e:
            self._logger.error(f"Database connection failed: {e}")
            raise ValueError(f"Database connection error: {e}")
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出：關閉數據庫連接"""
        if self._connection:
            self._connection.close()
            self._connection = None
            self._logger.debug("Database connection closed")
    
    def _validate_schema(self):
        """驗證數據庫表結構"""
        try:
            cursor = self._connection.cursor()
            
            # 檢查 articles_index 表是否存在
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='articles_index'"
            )
            if not cursor.fetchone():
                raise ValueError("Required table 'articles_index' not found")
            
            # 檢查必需欄位
            cursor.execute("PRAGMA table_info(articles_index)")
            columns = [row[1] for row in cursor.fetchall()]
            
            required_columns = {'id', 'title', 'url', 'published', 'stage1_result', 'stage1_confidence'}
            missing_columns = required_columns - set(columns)
            
            if missing_columns:
                raise ValueError(f"Missing required columns in articles_index: {missing_columns}")
                
        except sqlite3.Error as e:
            self._logger.error(f"Schema validation failed: {e}")
            raise ValueError(f"Database schema validation error: {e}")
    
    def _map_row_to_record(self, row: sqlite3.Row) -> URLRecord:
        """將數據庫行映射到 URLRecord"""
        published = row['published']
        if published and isinstance(published, str):
            # 如果 published 以字符串形式存儲，轉換為 datetime
            try:
                published = datetime.fromisoformat(published.replace('Z', '+00:00'))
            except ValueError:
                published = None
        
        return URLRecord(
            id=row['id'],
            title=row['title'] or '',
            url=row['url'] or '',
            published=published,
            result=row['result'] or '',  # 使用 SQL 別名
            confidence=row['confidence'] or ''  # 使用 SQL 別名
        )
    
    def query_by_result(self, result: str = "relevant", limit: Optional[int] = None) -> List[URLRecord]:
        """
        依據結果類型查詢 URL 記錄 - Phase 11 版本，供 Profile 配置對比使用
        
        Args:
            result: 篩選結果類型 ("relevant", "irrelevant", "uncertain", "error")
            limit: 限制筆數（可選）
            
        Returns:
            符合條件的 URLRecord 清單，按發布時間降序排序
            
        Raises:
            ValueError: 當參數無效或數據庫連接失敗時
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")
        
        try:
            # 構建簡化查詢
            query_sql = """
                SELECT id, title, url, published, stage1_result as result, stage1_confidence as confidence
                FROM articles_index
                WHERE stage1_result = ?
                ORDER BY published IS NULL ASC, published DESC
            """
            
            params = [result]
            
            # 添加限制筆數
            if limit is not None:
                if not isinstance(limit, int) or limit <= 0:
                    raise ValueError("limit must be a positive integer if provided")
                query_sql += " LIMIT ?"
                params.append(limit)
            
            self._logger.debug(f"Querying for result='{result}', limit={limit}")
            
            # 執行查詢
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            
            # 映射結果
            records = [self._map_row_to_record(row) for row in rows]
            
            self._logger.debug(f"Query returned {len(records)} records")
            
            return records
            
        except sqlite3.Error as e:
            self._logger.error(f"Query execution failed: {e}")
            raise ValueError(f"Database query error: {e}")
    
    def query_sample(self, result: str = "relevant", limit: int = 10) -> List[URLRecord]:
        """
        隨機抽樣查詢 - Phase 10 專用
        
        Args:
            result: 篩選結果類型
            limit: 抽樣數量
            
        Returns:
            隨機抽樣的 URLRecord 清單
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")
        
        try:
            # 隨機抽樣查詢
            query_sql = """
                SELECT id, title, url, published, stage1_result as result, stage1_confidence as confidence
                FROM articles_index
                WHERE stage1_result = ?
                ORDER BY RANDOM()
                LIMIT ?
            """
            
            params = [result, limit]
            
            self._logger.debug(f"Random sampling: result='{result}', limit={limit}")
            
            # 執行查詢
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            
            # 映射結果
            records = [self._map_row_to_record(row) for row in rows]
            
            self._logger.debug(f"Random sample returned {len(records)} records")
            
            return records
            
        except sqlite3.Error as e:
            self._logger.error(f"Random sampling failed: {e}")
            raise ValueError(f"Database query error: {e}")
    
    def query_by_id(self, article_id: int) -> List[URLRecord]:
        """
        依據文章 ID 查詢單一記錄 - Phase 10 新增功能
        
        Args:
            article_id: 文章 ID
            
        Returns:
            包含單一 URLRecord 的清單（如果找到），否則為空清單
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")
        
        try:
            # 依 ID 查詢
            query_sql = """
                SELECT id, title, url, published, stage1_result as result, stage1_confidence as confidence
                FROM articles_index
                WHERE id = ?
            """
            
            params = [article_id]
            
            self._logger.debug(f"Querying by ID: {article_id}")
            
            # 執行查詢
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            
            # 映射結果
            records = [self._map_row_to_record(row) for row in rows]
            
            self._logger.debug(f"Query by ID returned {len(records)} records")
            
            return records
            
        except sqlite3.Error as e:
            self._logger.error(f"Query by ID failed: {e}")
            raise ValueError(f"Database query error: {e}")
