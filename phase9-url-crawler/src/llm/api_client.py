"""LLMClient - LLM API 客戶端"""

from typing import Optional
from src.models import LLMResult


class LLMClient:
    """LLM API 客戶端"""
    
    def __init__(self, 
                 provider: Optional[str] = None, 
                 model: Optional[str] = None,
                 temperature: Optional[float] = None,
                 max_completion_tokens: Optional[int] = None,
                 api_key: Optional[str] = None):
        """初始化 LLM 客戶端
        
        Args:
            provider: LLM 提供商，None 時使用 LLM_PROVIDER 環境變數（預設 openai）
            model: 模型名稱，None 時使用 LLM_MODEL 環境變數（預設 gpt-5-mini）
            temperature: 溫度參數，None 時使用 LLM_TEMPERATURE 環境變數（預設 1）
            max_completion_tokens: 最大輸出 token 數，None 時使用 LLM_MAX_TOKENS 環境變數（預設 8000）
            api_key: API Key，None 時根據 provider 使用對應環境變數 (OPENAI_API_KEY/ANTHROPIC_API_KEY)
        """
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.max_completion_tokens = max_completion_tokens
        self.api_key = api_key
        
    def call_API(self, content: str, prompt: str) -> LLMResult:
        """調用 LLM API，返回結構化數據
        
        Args:
            content: 要處理的 Markdown 內容
            prompt: 系統 prompt 指令
            
        Returns:
            LLMResult: 包含處理結果、狀態和錯誤信息
            
        Raises:
            LLMAPIError: API 調用失敗時拋出
        """
        raise NotImplementedError("LLMClient.call_API() - To be implemented")
        
    def get_token_usage(self, prompt: str, completion: str = "") -> dict:
        """計算 prompt 與 completion 的 token 使用量

        Args:
            prompt (str): 輸入文本
            completion (str, optional): 模型輸出文本，預設為空字串

        Returns:
            dict: {
                "prompt_tokens": int,
                "completion_tokens": int,
            }
        """
        raise NotImplementedError("LLMClient.get_token_usage() - To be implemented")
