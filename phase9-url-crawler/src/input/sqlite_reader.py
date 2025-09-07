"""SQLiteReader - Phase 8 數據庫讀取"""

from typing import Optional, List
from datetime import datetime
from ..models import URLRecord


class SQLiteReader:
    """Phase 8 數據庫讀取器"""
    
    def __init__(self, db_path: str):
        """初始化數據庫連接，從環境變數讀取預設篩選條件"""
        self.db_path = db_path
    
    def query(self, 
             result: Optional[List[str]] = None,         # stage1_result 篩選，None 則使用 .env 預設值
             confidence: Optional[List[str]] = None,     # stage1_confidence 篩選，None 則使用 .env 預設值
             published_from: Optional[datetime] = None,  # 發布時間範圍 - 起始，None 則使用 .env 預設值
             published_to: Optional[datetime] = None,    # 發布時間範圍 - 結束，None 則使用 .env 預設值
             ) -> List[URLRecord]:
        """查詢符合條件的 URL 記錄
        
        Args:
            result: 篩選結果清單，None 時使用 DEFAULT_RESULT_FILTER 環境變數
            confidence: 信心度清單，None 時使用 DEFAULT_CONFIDENCE_FILTER 環境變數
            published_from: 發布時間起始點，None 時使用 DEFAULT_PUBLISHED_FROM 環境變數
            published_to: 發布時間結束點，None 時使用 DEFAULT_PUBLISHED_TO 環境變數
            
        Returns:
            符合條件的 URLRecord 清單，按發布時間降序排序
        """
        raise NotImplementedError("SQLiteReader.query() - To be implemented")