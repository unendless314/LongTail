"""SQLiteReader - SQLite DB at DB_PATH 讀取器"""

import sqlite3
import logging
from typing import Optional, List, Any
from datetime import datetime
from pathlib import Path

from src.models import URLRecord
from src.config import Config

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
    """SQLite 數據庫讀取器，支持依賴注入和上下文管理"""
    
    def __init__(self, db_path: Optional[str] = None, config: Optional[Config] = None, *, read_only: bool = True):
        """
        初始化 SQLite 讀取器
        
        Args:
            db_path: 數據庫路徑，None 時使用 config.DB_PATH
            config: 配置實例，None 時創建新 Config 實例
        """
        self.config = config or Config()
        self.db_path = db_path or self.config.DB_PATH
        self.read_only = read_only
        self._connection = None
        self._logger = logging.getLogger('phase9.sqlite_reader')
    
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
    
    def _validate_params(self, result: Optional[List[str]], confidence: Optional[List[str]], 
                        published_from: Optional[datetime], published_to: Optional[datetime]):
        """驗證查詢參數"""
        # 類型檢查（先做類型檢查，再檢查空列表）
        if result is not None:
            if not isinstance(result, list) or not all(isinstance(r, str) for r in result):
                raise ValueError("result must be a list of strings")
            if not result:  # 空列表
                raise ValueError("result list cannot be empty")
        
        if confidence is not None:
            if not isinstance(confidence, list) or not all(isinstance(c, str) for c in confidence):
                raise ValueError("confidence must be a list of strings")
            if not confidence:  # 空列表
                raise ValueError("confidence list cannot be empty")
        
        # 至少需要一個篩選條件（在類型檢查之後）
        has_filter = bool(
            result or 
            confidence or 
            published_from or 
            published_to
        )
        
        if not has_filter:
            raise ValueError("At least one filter condition must be provided")
        
        # 日期範圍檢查
        if published_from and published_to:
            if published_from > published_to:
                raise ValueError("published_from must be <= published_to")
    
    def _build_query(self, result: Optional[List[str]], confidence: Optional[List[str]], 
                    published_from: Optional[datetime], published_to: Optional[datetime],
                    limit: Optional[int] = None) -> tuple[str, List[Any]]:
        """構建參數化 SQL 查詢"""
        base_query = """
            SELECT id, title, url, published, stage1_result as result, stage1_confidence as confidence
            FROM articles_index
        """
        
        where_clauses = []
        params = []
        
        # result 篩選（IN 子句）
        if result:
            placeholders = ','.join('?' * len(result))
            where_clauses.append(f"stage1_result IN ({placeholders})")
            params.extend(result)
        
        # confidence 篩選（IN 子句）
        if confidence:
            placeholders = ','.join('?' * len(confidence))
            where_clauses.append(f"stage1_confidence IN ({placeholders})")
            params.extend(confidence)
        
        # 日期範圍篩選
        if published_from:
            where_clauses.append("published >= ?")
            params.append(published_from)
        
        if published_to:
            where_clauses.append("published <= ?")
            params.append(published_to)
        
        # 組合 WHERE 子句
        if where_clauses:
            base_query += " WHERE " + " AND ".join(where_clauses)
        
        # 排序：NULL 值在最後，然後按 published 降序
        base_query += " ORDER BY published IS NULL ASC, published DESC"
        
        # 限制筆數（可選）
        if limit is not None:
            if not isinstance(limit, int) or limit <= 0:
                raise ValueError("limit must be a positive integer if provided")
            base_query += " LIMIT ?"
            params.append(limit)

        return base_query, params
    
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
            result=row['result'] or '',
            confidence=row['confidence'] or ''
        )
    
    def query(self, 
             result: Optional[List[str]] = None,         # stage1_result 篩選，None 則使用 config 預設值
             confidence: Optional[List[str]] = None,     # stage1_confidence 篩選，None 則使用 config 預設值
             published_from: Optional[datetime] = None,  # 發布時間範圍 - 起始，None 則使用 config 預設值
             published_to: Optional[datetime] = None,    # 發布時間範圍 - 結束，None 則使用 config 預設值
             limit: Optional[int] = None,                # 限制筆數（可選）
             ) -> List[URLRecord]:
        """
        查詢符合條件的 URL 記錄
        
        Args:
            result: 篩選結果清單，None 時使用 config.DEFAULT_RESULT_FILTER
            confidence: 信心度清單，None 時使用 config.DEFAULT_CONFIDENCE_FILTER  
            published_from: 發布時間起始點，None 時使用 config.DEFAULT_PUBLISHED_FROM
            published_to: 發布時間結束點，None 時使用 config.DEFAULT_PUBLISHED_TO
            
        Returns:
            符合條件的 URLRecord 清單，按發布時間降序排序
            
        Raises:
            ValueError: 當參數無效或數據庫連接失敗時
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")
        
        # 僅當所有參數都為 None 時才使用 config 預設值
        all_params_none = all(param is None for param in [result, confidence, published_from, published_to])
        if all_params_none:
            result = self.config.DEFAULT_RESULT_FILTER if self.config.DEFAULT_RESULT_FILTER else None
            confidence = self.config.DEFAULT_CONFIDENCE_FILTER if self.config.DEFAULT_CONFIDENCE_FILTER else None
            if self.config.DEFAULT_PUBLISHED_FROM:
                published_from = self.config.parse_date_filter(self.config.DEFAULT_PUBLISHED_FROM)
            if self.config.DEFAULT_PUBLISHED_TO:
                published_to = self.config.parse_date_filter(self.config.DEFAULT_PUBLISHED_TO)
        
        try:
            # 參數驗證
            self._validate_params(result, confidence, published_from, published_to)
            
            # 構建查詢
            query_sql, params = self._build_query(result, confidence, published_from, published_to, limit)
            
            # 記錄查詢摘要（DEBUG 級別）
            filter_summary = {
                'result': result,
                'confidence': confidence,
                'published_from': published_from.isoformat() if published_from else None,
                'published_to': published_to.isoformat() if published_to else None
            }
            self._logger.debug(f"Query filter summary: {filter_summary}")
            
            # 執行查詢
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            
            # 映射結果
            records = [self._map_row_to_record(row) for row in rows]
            
            self._logger.debug(f"Query returned {len(records)} records")
            
            return records
            
        except ValueError:
            self._logger.error(f"Parameter validation failed")
            raise  # Re-raise ValueError for VALIDATION_ERROR mapping
        except sqlite3.Error as e:
            self._logger.error(f"Query execution failed: {e}")
            raise ValueError(f"Database query error: {e}")
