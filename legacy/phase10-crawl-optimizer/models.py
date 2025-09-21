"""
Phase 10 資料模型
直接複用 Phase 9 的 URLRecord 結構
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class URLRecord:
    """從 Phase 8 資料庫讀取的 URL 記錄"""
    id: int                    # 文章 ID（也用於檔名/序列化）
    title: str                 # 文章標題（檔名用途）
    url: str                   # 目標 URL
    published: datetime        # 發布時間（查詢篩選）
    result: str                # 分類結果：relevant|irrelevant|uncertain|error
    confidence: str            # 置信度：high|medium|low|unknown


@dataclass
class CrawlResult:
    """爬取結果 - Phase 10 專用"""
    url_record: URLRecord      # 原始 URL 記錄
    content_type: str          # 'raw' | 'filtered'
    markdown_content: str      # 爬取的 Markdown 內容
    success: bool              # 爬取是否成功
    file_path: str             # 保存的檔案路徑
    error_message: Optional[str] = None  # 錯誤訊息（如有）