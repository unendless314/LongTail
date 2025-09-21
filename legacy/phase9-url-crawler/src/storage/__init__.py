"""
Storage layer for Phase 9 URL Crawler

存儲服務層，負責各種數據的持久化存儲：
- 原始 Markdown 存儲
- 處理結果存儲  
- 事件日誌存儲
- 進度狀態管理
- 分析報告存儲
"""

from .raw_storage import RawStorage
from .processed_storage import ProcessedStorage

# Epic 7 Observability Storage Components
from .event_storage import EventStorage
from .progress_storage import ProgressStorage
from .analytics_storage import AnalyticsStorage

# 匯出異常類供使用者使用
from ..errors import FileSystemError, ErrorType

__all__ = [
    # Core storage components
    'RawStorage',
    'ProcessedStorage',
    
    # Epic 7 observability storage
    'EventStorage', 
    'ProgressStorage',
    'AnalyticsStorage',
    
    # Error handling
    'FileSystemError',
    'ErrorType',
]