"""
Phase 17 LLM篩選模塊 - 核心數據模型
定義所有組件間共用的數據結構
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class URLRecord:
    """從 Phase 16 數據庫讀取的 URL 記錄"""
    id: int
    title: str
    url: str
    summary: str
    published: datetime


@dataclass
class ScreeningResult:
    """LLM 篩選結果"""
    url_id: int
    result: str  # relevant, irrelevant, uncertain
    confidence: str  # high, medium, low
    evaluated_at: datetime


@dataclass
class BatchResult:
    """單批次處理結果"""
    batch_number: int
    articles_count: int
    successful_count: int
    failed_count: int
    processing_time: float
    prompt_tokens: int
    completion_tokens: int
    results: list[ScreeningResult]
    error_message: str = None


@dataclass
class ProcessingReport:
    """完整處理報告"""
    total_processed: int
    successful_count: int
    error_count: int
    relevant_count: int
    irrelevant_count: int
    uncertain_count: int
    processing_time: float
    total_batches: int
    prompt_tokens: int      # 輸入 tokens 總計
    completion_tokens: int  # 輸出 tokens 總計
    batch_results: list[BatchResult]


@dataclass
class ConfigData:
    """配置數據結構"""
    # ChatGPT 配置
    chatgpt_model: str
    chatgpt_max_tokens: int
    chatgpt_temperature: float
    chatgpt_max_retries: int
    chatgpt_timeout: int

    # 處理配置
    batch_size: int
    enable_progress: bool

    # 數據庫配置
    db_path: str
    db_timeout: int
    db_max_retries: int

    # 日誌配置
    log_level: str
    log_dir: str

    # 提示詞
    system_prompt: str
    user_template: str