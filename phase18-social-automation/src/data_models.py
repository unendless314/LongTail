"""
Phase 18 核心資料結構定義

定義系統中使用的所有資料類別，包括：
- 輸入文章結構
- API 回應格式
- 處理結果格式
- Token 使用統計
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime


@dataclass
class ArticleInput:
    """輸入文章數據結構"""
    id: str                 # 文章 ID (如 "2370")
    title: str             # 文章標題
    content: str           # Markdown 內容
    file_path: str         # 原始檔案路徑

    def __post_init__(self):
        """驗證輸入資料的完整性"""
        if not self.id:
            raise ValueError("Article ID cannot be empty")
        if not self.content:
            raise ValueError("Article content cannot be empty")
        if len(self.id) > 200:
            raise ValueError("Article ID too long (max 200 characters)")


@dataclass
class TokenUsage:
    """Token 使用統計"""
    input_tokens: int
    output_tokens: int
    total_tokens: int

    def __post_init__(self):
        """驗證 token 統計的一致性"""
        if self.total_tokens != self.input_tokens + self.output_tokens:
            self.total_tokens = self.input_tokens + self.output_tokens

    @classmethod
    def from_gemini_response(cls, usage_metadata) -> 'TokenUsage':
        """從 Gemini API 回應創建 TokenUsage"""
        return cls(
            input_tokens=usage_metadata.prompt_token_count,
            output_tokens=usage_metadata.candidates_token_count,
            total_tokens=usage_metadata.total_token_count
        )

    @classmethod
    def from_chatgpt_response(cls, usage) -> 'TokenUsage':
        """從 ChatGPT API 回應創建 TokenUsage"""
        return cls(
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens
        )

    def format_display(self) -> str:
        """格式化顯示 token 使用量"""
        return f"{self.input_tokens:,} / {self.output_tokens:,}"


@dataclass
class APIResponse:
    """API 回應統一格式"""
    provider: str          # "gemini" or "chatgpt"
    success: bool
    content: str
    token_usage: TokenUsage
    error_message: Optional[str] = None
    processing_time: float = 0.0

    @classmethod
    def success_response(cls, provider: str, content: str, token_usage: TokenUsage,
                        processing_time: float = 0.0) -> 'APIResponse':
        """創建成功回應"""
        return cls(
            provider=provider,
            success=True,
            content=content,
            token_usage=token_usage,
            processing_time=processing_time
        )

    @classmethod
    def error_response(cls, provider: str, error_message: str,
                      processing_time: float = 0.0) -> 'APIResponse':
        """創建錯誤回應"""
        return cls(
            provider=provider,
            success=False,
            content="",
            token_usage=TokenUsage(0, 0, 0),
            error_message=error_message,
            processing_time=processing_time
        )


@dataclass
class ProcessResult:
    """單一平台處理結果"""
    article_id: str
    platform: str          # "Twitter", "LinkedIn", "IG"
    provider: str          # "gemini" or "chatgpt"
    content: str           # 生成的內容
    token_usage: TokenUsage
    file_path: str         # 輸出檔案路徑
    timestamp: datetime
    processing_time: float = 0.0  # API 處理時間（秒）

    def get_output_filename(self) -> str:
        """生成輸出檔名"""
        return f"{self.article_id}_{self.platform}.md"

    def format_content_with_metadata(self) -> str:
        """格式化輸出內容（包含 metadata）"""
        return f"""# 社群內容生成結果
> 生成模型：{self.provider}
> Token 使用：{self.token_usage.format_display()}
> 生成時間：{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

{self.content}"""


@dataclass
class BatchProcessResult:
    """批量處理結果統計"""
    total_files: int
    successful_files: int
    failed_files: int
    total_outputs: int
    total_api_calls: int
    total_tokens: TokenUsage
    processing_time: float
    results: List[ProcessResult]

    @property
    def success_rate(self) -> float:
        """計算成功率"""
        if self.total_files == 0:
            return 0.0
        return self.successful_files / self.total_files

    def get_summary(self) -> str:
        """獲取處理摘要"""
        return (
            f"批量處理完成 - "
            f"檔案: {self.successful_files}/{self.total_files} "
            f"({self.success_rate:.1%}), "
            f"輸出: {self.total_outputs}, "
            f"API調用: {self.total_api_calls}, "
            f"總Token: {self.total_tokens.format_display()}, "
            f"耗時: {self.processing_time:.1f}s"
        )


# 配置相關的資料結構
@dataclass
class APIConfig:
    """API 配置結構"""
    enabled: bool
    model: str
    timeout: int
    max_retries: int
    web_search_enabled: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'APIConfig':
        """從字典創建 API 配置"""
        return cls(
            enabled=data.get('enabled', False),
            model=data.get('model', ''),
            timeout=data.get('timeout', 120),
            max_retries=data.get('max_retries', 3),
            web_search_enabled=data.get('web_search_enabled', False)
        )


@dataclass
class PlatformConfig:
    """平台配置結構"""
    system_prompt_file: str
    enabled: bool

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PlatformConfig':
        """從字典創建平台配置"""
        return cls(
            system_prompt_file=data.get('system_prompt_file', ''),
            enabled=data.get('enabled', False)
        )


@dataclass
class LoggingConfig:
    """日誌配置結構"""
    level: str
    file_enabled: bool
    file_path: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LoggingConfig':
        """從字典創建日誌配置"""
        return cls(
            level=data.get('level', 'INFO'),
            file_enabled=data.get('file_enabled', False),
            file_path=data.get('file_path', 'logs/phase18.log')
        )