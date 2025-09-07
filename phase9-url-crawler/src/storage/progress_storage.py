"""ProgressStorage - 進度狀態"""

from typing import Optional, Dict, Any
from datetime import datetime


class ProgressStorage:
    """進度狀態存儲器"""
    
    def __init__(self, storage_path: str = "data/progress.db"):
        """初始化進度存儲"""
        self.storage_path = storage_path
        
    def save_status(self, 
                   article_id: int,
                   status: str,
                   started_at: Optional[datetime] = None,
                   completed_at: Optional[datetime] = None,
                   error_message: Optional[str] = None,
                   input_tokens: Optional[int] = None,
                   output_tokens: Optional[int] = None) -> None:
        """保存處理狀態和 token 使用統計
        
        Args:
            article_id: 文章 ID
            status: pending/processing/success/failed
            started_at: 開始時間
            completed_at: 完成時間
            error_message: 錯誤訊息
            input_tokens: LLM 輸入 token 數量
            output_tokens: LLM 輸出 token 數量
        """
        raise NotImplementedError("ProgressStorage.save_status() - To be implemented")
        
    def get_stats(self) -> Dict[str, Any]:
        """獲取統計信息
        
        Returns:
            包含 total_articles, processed_count, success_count, 
            failed_count, unit_processing_time, token_usage 等統計數據的字典
        """
        raise NotImplementedError("ProgressStorage.get_stats() - To be implemented")