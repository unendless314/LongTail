# src/data_types.py - Phase 13 LLM 內容增強系統數據結構

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from enum import Enum


class ProcessingStatus(Enum):
    """文件處理狀態枚舉"""
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ArticleData:
    """文章數據結構"""
    id: int                    # 從檔名提取的 URL ID，轉為整數 (如 001→1, 1297→1297)
    title: str                 # 從檔名提取的文章標題
    summary: str               # 摘要 (必需)
    keywords: List[str]        # 關鍵詞 (必需)
    metadata: Dict[str, Any]   # 其他 YAML 欄位
    headings: List[str]        # 標題列表
    filename: str              # 原始檔名
    status: ProcessingStatus = ProcessingStatus.SUCCESS  # 處理狀態


@dataclass
class ProcessingError:
    """文件處理錯誤信息"""
    filename: str              # 發生錯誤的檔名
    error_type: str           # 錯誤類型 (yaml_missing, required_field_missing, filename_parse_error, etc.)
    error_message: str        # 錯誤詳細信息
    line_number: Optional[int] = None  # 錯誤行號（如果適用）


@dataclass
class ProcessingStats:
    """處理統計信息"""
    total_files: int = 0              # 總文件數
    success_count: int = 0            # 成功處理數
    failed_count: int = 0             # 失敗數
    skipped_count: int = 0            # 跳過數
    errors: List[ProcessingError] = None  # 錯誤詳情列表

    def __post_init__(self):
        if self.errors is None:
            self.errors = []

    @property
    def success_rate(self) -> float:
        """成功率（百分比）"""
        if self.total_files == 0:
            return 0.0
        return (self.success_count / self.total_files) * 100

    def add_error(self, error: ProcessingError):
        """添加錯誤記錄"""
        self.errors.append(error)
        self.failed_count += 1
        self.total_files += 1

    def add_success(self):
        """添加成功記錄"""
        self.success_count += 1
        self.total_files += 1

    def add_skip(self):
        """添加跳過記錄"""
        self.skipped_count += 1
        self.total_files += 1


@dataclass
class TokenStats:
    """Token 使用統計"""
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        """總 token 數"""
        return self.prompt_tokens + self.completion_tokens

    def add_usage(self, prompt: int, completion: int):
        """累積 token 使用量"""
        self.prompt_tokens += prompt
        self.completion_tokens += completion


@dataclass
class APIResponse:
    """LLM API 單次回應結果"""
    content: str                    # 回應內容
    token_usage: TokenStats        # Token 使用統計
    success: bool                   # 是否成功
    error_message: Optional[str] = None  # 錯誤信息（如果失敗）
    retry_count: int = 0           # 重試次數


@dataclass
class APIResult:
    """API 處理器完整結果"""
    content: str                    # LLM 生成的報告內容
    token_stats: TokenStats        # 總 Token 使用統計
    success: bool                   # 整體是否成功
    api_calls: int = 1             # API 調用次數
    total_retry_count: int = 0     # 總重試次數
    error_message: Optional[str] = None  # 錯誤信息


@dataclass
class OverviewData:
    """總覽數據結構（用於 JSON 輸出）"""
    articles: List[Dict[str, Any]]  # 文章列表（字典格式，便於 JSON 序列化）
    generated_at: str               # 生成時間戳
    total_count: int                # 文章總數
    processing_stats: ProcessingStats  # 處理統計


@dataclass
class SystemConfig:
    """系統配置數據結構（供 config.py 使用）"""
    # LLM 設定
    llm_model: str
    llm_temperature: float
    llm_max_tokens: int
    llm_timeout: int

    # 處理選項
    extract_only: bool
    generate_csv: bool

    # YAML 欄位配置
    required_fields: List[str]

    # 路徑配置
    input_dir: str
    output_dir: str
    prompt_template: str

    # 輸出格式配置
    report_filename: str
    overview_filename: str
    overview_csv_filename: Optional[str] = None