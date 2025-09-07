"""PromptLoader - Prompt 管理"""

from typing import Optional


class PromptLoader:
    """Prompt 載入器"""
    
    def __init__(self, prompts_dir: Optional[str] = None):
        """初始化 Prompt 載入器
        
        Args:
            prompts_dir: prompt 模板目錄，None 時使用 PROMPTS_DIR 環境變數（預設 prompts）
        """
        self.prompts_dir = prompts_dir
        
    def load_template(self, template_name: Optional[str] = None) -> str:
        """從檔案載入 prompt 模板
        
        Args:
            template_name: prompt 模板檔案名稱（不含 .txt 副檔名），
                          None 時使用 DEFAULT_PROMPT 環境變數（預設 v1_basic）
        """
        raise NotImplementedError("PromptLoader.load_template() - To be implemented")
    
    def build_prompt(self, template: str, variables: dict) -> str:
        """將變數填入模板，組裝完整 prompt"""
        raise NotImplementedError("PromptLoader.build_prompt() - To be implemented")