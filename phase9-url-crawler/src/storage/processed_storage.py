"""ProcessedStorage - 處理結果存儲"""


class ProcessedStorage:
    """處理結果存儲器"""
    
    def __init__(self, output_dir: str):
        """初始化處理結果存儲"""
        self.output_dir = output_dir
        
    def save_processed_file(self, 
                           article_id: int,
                           content: str,
                           title: str,
                           project: str) -> str:
        """保存處理後的結構化資料
        
        Args:
            article_id: 文章 ID
            content: 處理後內容
            title: 文章標題（用於檔名）
            project: 項目名稱（用於檔名）
        
        Returns:
            檔案路徑（成功時），失敗時拋出 FileSystemError
        """
        raise NotImplementedError("ProcessedStorage.save_processed_file() - To be implemented")