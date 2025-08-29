"""
AI 分析模組基礎抽象層

定義所有 AI 分析器的統一介面和基礎配置。
支援 Mock 和 Real 實作的無縫切換。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
import logging
import time
import os

logger = logging.getLogger(__name__)


@dataclass
class AIConfig:
    """AI 分析器配置"""
    
    # API 設定
    api_key: Optional[str] = None
    model_name: str = "gpt-5-mini"  # 統一使用項目標準模型
    base_url: Optional[str] = None
    
    # 重試和超時
    max_retries: int = 3
    timeout_seconds: int = 60
    retry_delay_base: float = 1.0  # 指數退避基數
    
    # 批量處理
    batch_size: int = 20
    enable_batching: bool = True
    
    # Mock 模式設定
    mock_mode: bool = False
    mock_delay_seconds: float = 0.5  # Mock 延遲模擬
    
    # 成本控制
    enable_cost_tracking: bool = True
    budget_warning_threshold: float = 0.8  # 80% 預算時警告
    
    def __post_init__(self):
        """配置後處理"""
        # 自動檢測 Mock 模式
        if self.api_key is None and not os.getenv('OPENAI_API_KEY'):
            self.mock_mode = True
            logger.warning("🤖 未檢測到 OPENAI_API_KEY，自動啟用 Mock 模式")


@dataclass 
class AIResponse:
    """AI 分析回應標準格式"""
    
    # 回應內容
    content: Union[str, Dict, List]
    success: bool = True
    
    # 成本資訊
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    
    # 效能資訊
    response_time: float = 0.0
    retry_count: int = 0
    
    # 除錯資訊
    model_used: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    error_message: Optional[str] = None
    
    # 批量處理資訊
    batch_id: Optional[str] = None
    batch_size: int = 1
    items_processed: int = 1


class AIAnalyzer(ABC):
    """AI 分析器抽象基類"""
    
    def __init__(self, config: AIConfig):
        self.config = config
        self.call_count = 0
        self.total_cost = 0.0
        self.total_tokens = 0
        
        logger.info(f"🤖 初始化 {self.__class__.__name__} ({'Mock' if config.mock_mode else 'Real'} 模式)")
    
    @abstractmethod
    def analyze(self, input_data: Any, **kwargs) -> AIResponse:
        """分析輸入資料並返回結果"""
        pass
    
    def _record_call(self, response: AIResponse) -> None:
        """記錄 API 調用統計"""
        self.call_count += 1
        self.total_cost += response.estimated_cost
        self.total_tokens += response.total_tokens
        
        if self.config.enable_cost_tracking:
            logger.debug(f"📊 API 調用 #{self.call_count}: "
                        f"${response.estimated_cost:.4f}, "
                        f"{response.total_tokens} tokens, "
                        f"{response.response_time:.2f}s")
    
    def _handle_retry(self, attempt: int, error: Exception) -> float:
        """處理重試邏輯，返回延遲時間"""
        if attempt >= self.config.max_retries:
            raise error
        
        delay = self.config.retry_delay_base * (2 ** attempt)  # 指數退避
        logger.warning(f"⚠️ API 調用失敗 (嘗試 {attempt + 1}/{self.config.max_retries}): {error}")
        logger.info(f"🔄 {delay:.1f}秒後重試...")
        
        return delay
    
    def get_stats(self) -> Dict[str, Any]:
        """取得調用統計"""
        return {
            'call_count': self.call_count,
            'total_cost': self.total_cost,
            'total_tokens': self.total_tokens,
            'average_cost_per_call': self.total_cost / max(self.call_count, 1),
            'average_tokens_per_call': self.total_tokens / max(self.call_count, 1),
            'mode': 'mock' if self.config.mock_mode else 'real'
        }
    
    def reset_stats(self) -> None:
        """重置統計"""
        self.call_count = 0
        self.total_cost = 0.0
        self.total_tokens = 0
        logger.info(f"🔄 {self.__class__.__name__} 統計已重置")


class MockAIAnalyzer(AIAnalyzer):
    """Mock AI 分析器基類"""
    
    def analyze(self, input_data: Any, **kwargs) -> AIResponse:
        """Mock 分析實作"""
        start_time = time.time()
        
        # 模擬處理延遲
        if self.config.mock_delay_seconds > 0:
            time.sleep(self.config.mock_delay_seconds)
        
        # 模擬 token 計算
        input_tokens = self._estimate_tokens(input_data)
        output_tokens = self._estimate_output_tokens(input_data)
        total_tokens = input_tokens + output_tokens
        
        # 模擬成本計算 (gpt-5-mini 價格)
        estimated_cost = (input_tokens * 0.0003 + output_tokens * 0.0003) / 1000
        
        response_time = time.time() - start_time
        
        # 生成 Mock 回應
        mock_content = self._generate_mock_content(input_data, **kwargs)
        
        response = AIResponse(
            content=mock_content,
            success=True,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost=estimated_cost,
            response_time=response_time,
            model_used=f"mock-{self.config.model_name}",
            batch_size=kwargs.get('batch_size', 1),
            items_processed=kwargs.get('items_processed', 1)
        )
        
        self._record_call(response)
        return response
    
    def _estimate_tokens(self, input_data: Any) -> int:
        """估算輸入 token 數量"""
        if isinstance(input_data, str):
            return len(input_data.split()) * 1.3  # 粗略估算
        elif isinstance(input_data, list):
            return sum(self._estimate_tokens(item) for item in input_data)
        elif isinstance(input_data, dict):
            return sum(self._estimate_tokens(str(v)) for v in input_data.values())
        else:
            return len(str(input_data).split()) * 1.3
    
    @abstractmethod
    def _estimate_output_tokens(self, input_data: Any) -> int:
        """估算輸出 token 數量（子類實作）"""
        pass
    
    @abstractmethod  
    def _generate_mock_content(self, input_data: Any, **kwargs) -> Any:
        """生成 Mock 內容（子類實作）"""
        pass