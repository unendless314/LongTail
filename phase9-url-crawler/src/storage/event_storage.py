"""EventStorage - 事件存儲"""

from typing import Dict, Any


class EventStorage:
    """事件存儲器"""
    
    def __init__(self, logs_dir: str = "data/logs"):
        """初始化事件存儲"""
        self.logs_dir = logs_dir
        
    def log_event(self, 
                 event_type: str, 
                 article_id: int,
                 context: Dict[str, Any],
                 category: str = "system") -> None:
        """記錄事件
        
        Args:
            event_type: 事件類型 (crawl_started, llm_success 等)
            article_id: 關聯的文章 ID
            context: 事件上下文資料
            category: 事件分類 (crawl, llm, system)
        """
        raise NotImplementedError("EventStorage.log_event() - To be implemented")