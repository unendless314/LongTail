"""Data Models for Phase 9 URL-to-Markdown Crawler"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class URLRecord:
    """URL 資料結構 (匹配 Phase 8 資料庫 articles_index 表)"""
    id: int                    # articles_index.id - 用於序列化爬蟲和檔案命名
    title: str                 # articles_index.title - 傳遞至存儲層用於檔案命名
    url: str                   # articles_index.url - 用於爬蟲目標
    published: datetime        # articles_index.published - 用於查詢篩選
    result: str               # articles_index.stage1_result - 用於查詢篩選 (relevant/irrelevant/uncertain/error)
    confidence: str           # articles_index.stage1_confidence - 用於查詢篩選 (high/medium/low/unknown)


@dataclass
class CrawlResult:
    """爬取結果"""
    url: str                        # 爬取的 URL
    markdown: str                   # 轉換後的 Markdown 內容
    status: str                     # 爬取狀態: success/failed
    error: Optional[str] = None     # 簡單錯誤類型: network_error/timeout_error/parse_error等
    timestamp: datetime = field(default_factory=datetime.now)  # 爬取時間戳（日誌記錄必需）


@dataclass
class LLMResult:
    """LLM 處理結果"""
    processed_content: str
    status: str             # 'success' | 'failed'
    error: Optional[str] = None