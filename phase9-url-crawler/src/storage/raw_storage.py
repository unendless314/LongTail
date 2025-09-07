"""RawStorage - 原始 Markdown 存儲"""


class RawStorage:
    """原始 Markdown 存儲器"""
    
    def __init__(self, output_dir: str):
        """初始化原始存儲"""
        self.output_dir = output_dir
        
    def save_markdown_file(self, 
                          article_id: int, 
                          content: str,
                          title: str,
                          project: str) -> str:
        """保存原始 Markdown 檔案
        
        Args:
            article_id: 文章 ID
            content: Markdown 內容
            title: 文章標題（用於檔名）
            project: 項目名稱（來自 LLM，用於檔名）
            
        Returns:
            檔案路徑（成功時），失敗時拋出 FileSystemError
        """
        raise NotImplementedError("RawStorage.save_markdown_file() - To be implemented")