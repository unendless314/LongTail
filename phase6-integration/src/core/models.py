"""
Phase 6 數據模型定義

基於穩妥的 schema 設計：僅信任 RSS 確定性欄位，
讓 AI 重新分析和補齊項目信息，避免 RSS 清洗誤差累積。
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
import csv
import re
from pathlib import Path
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)


class ArticleValidationError(Exception):
    """Article 數據驗證錯誤"""
    def __init__(self, field: str, value: Any, message: str):
        self.field = field
        self.value = value
        self.message = message
        super().__init__(f"欄位 '{field}' 驗證失敗: {message} (值: {value})")


@dataclass
class Article:
    """
    文章數據模型 - 基於穩妥的確定性輸入設計
    
    Phase 1 確定性輸入 (RSS 可靠欄位):
    - id, title, url, publish_time, source
    
    Phase 6 AI 重新分析補齊 (避免信任 RSS 中間判斷):
    - project_name, confidence, keywords, relevance_score 等
    """
    
    # === Phase 1 確定性輸入 (高可信度) ===
    id: int
    title: str
    url: str
    publish_time: datetime
    source: str
    
    # === Phase 6 AI 分析結果 (Step 1: 標題分析) ===
    relevance_score: Optional[float] = None      # 1-10 分相關性評分
    project_name: Optional[str] = None           # AI 識別的項目名稱
    confidence: Optional[str] = None             # AI 評估信心度 (high/medium/low)
    keywords: Optional[List[str]] = None         # AI 提取的關鍵詞列表
    project_category: Optional[str] = None       # AI 項目分類 (DeFi/NFT/Infrastructure等)
    urgency_level: Optional[str] = None          # AI 評估緊急度 (Breaking/Launch/Update等)
    
    # === Phase 6 爬蟲和深度分析 (Step 2-3) ===
    content: Optional[str] = None                # Step 2: 爬取的完整內容
    analysis_result: Optional[Dict[str, Any]] = None  # Step 3: 深度項目分析結果
    
    # === 批量處理控制欄位 ===
    batch_group: Optional[str] = None            # 批量處理分組標識
    processing_status: Optional[str] = field(default="pending")  # pending/processing/completed/failed
    discovery_time: Optional[datetime] = None    # Phase 6 處理時間戳
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """驗證 URL 格式合法性"""
        if not url or not url.strip():
            return False
        
        try:
            result = urlparse(url.strip())
            return all([result.scheme, result.netloc]) and result.scheme in ['http', 'https']
        except Exception:
            return False
    
    @staticmethod
    def validate_id(id_value: Any) -> int:
        """驗證並轉換 ID"""
        try:
            id_int = int(id_value)
            if id_int <= 0:
                raise ArticleValidationError('ID', id_value, 'ID 必須大於 0')
            return id_int
        except (ValueError, TypeError):
            raise ArticleValidationError('ID', id_value, 'ID 必須是有效整數')
    
    @staticmethod
    def parse_datetime(datetime_str: str, field_name: str) -> datetime:
        """
        解析時間字符串，支援多種格式和編碼
        
        支援格式:
        - 2025-08-28 10:09
        - 2025-08-27
        - ISO 格式等
        """
        if not datetime_str or not datetime_str.strip():
            logger.warning(f"{field_name} 為空，使用當前時間")
            return datetime.now()
        
        datetime_str = datetime_str.strip()
        
        # 嘗試多種時間格式
        formats = [
            '%Y-%m-%d %H:%M',    # 2025-08-28 10:09
            '%Y-%m-%d %H:%M:%S', # 2025-08-28 10:09:30
            '%Y-%m-%d',          # 2025-08-28
            '%Y/%m/%d %H:%M',    # 2025/08/28 10:09
            '%Y/%m/%d',          # 2025/08/28
            '%m/%d/%Y %H:%M',    # 08/28/2025 10:09
            '%m/%d/%Y',          # 08/28/2025
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(datetime_str, fmt)
            except ValueError:
                continue
        
        # 嘗試 ISO 格式
        try:
            return datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
        except ValueError:
            pass
        
        logger.warning(f"{field_name} 格式無法解析: {datetime_str}，使用當前時間")
        return datetime.now()
    
    @staticmethod
    def validate_required_field(value: str, field_name: str) -> str:
        """驗證必填字串欄位"""
        if not value or not value.strip():
            raise ArticleValidationError(field_name, value, f'{field_name} 不能為空')
        return value.strip()
    
    @classmethod
    def from_csv_row(cls, row: Dict[str, str], strict_validation: bool = True) -> 'Article':
        """
        從 CSV 行創建 Article 實例，包含完整的輸入驗證
        
        基於你提供的 CSV 格式:
        ID,項目名稱,信心度,關鍵詞,發現時間,文章標題,文章URL,發布時間,來源
        
        穩妥策略: 僅使用確定性欄位 (ID, 文章標題, 文章URL, 發布時間, 來源)
        丟棄 RSS 的 項目名稱/信心度/關鍵詞，讓 AI 重新判斷
        
        Args:
            row: CSV 行數據字典
            strict_validation: 是否啟用嚴格驗證模式
        """
        errors = []
        
        try:
            # 驗證 ID
            id_validated = cls.validate_id(row.get('ID', ''))
        except ArticleValidationError as e:
            if strict_validation:
                raise e
            errors.append(f"ID 驗證失敗: {e.message}")
            id_validated = 0  # 預設值
        
        try:
            # 驗證標題
            title_validated = cls.validate_required_field(row.get('文章標題', ''), '文章標題')
        except ArticleValidationError as e:
            if strict_validation:
                raise e
            errors.append(f"標題驗證失敗: {e.message}")
            title_validated = f"無標題_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        try:
            # 驗證 URL
            url_raw = row.get('文章URL', '').strip()
            if not cls.validate_url(url_raw):
                raise ArticleValidationError('文章URL', url_raw, '不是有效的 HTTP/HTTPS URL')
            url_validated = url_raw
        except ArticleValidationError as e:
            if strict_validation:
                raise e
            errors.append(f"URL 驗證失敗: {e.message}")
            url_validated = "https://example.com/invalid"
        
        try:
            # 驗證來源
            source_validated = cls.validate_required_field(row.get('來源', ''), '來源')
        except ArticleValidationError as e:
            if strict_validation:
                raise e
            errors.append(f"來源驗證失敗: {e.message}")
            source_validated = "未知來源"
        
        # 解析發布時間 (容錯性處理)
        publish_time = cls.parse_datetime(row.get('發布時間', ''), '發布時間')
        
        # 記錄警告
        if errors:
            logger.warning(f"ID {id_validated} 資料品質問題: {'; '.join(errors)}")
        
        return cls(
            id=id_validated,
            title=title_validated,
            url=url_validated,
            publish_time=publish_time,
            source=source_validated,
            discovery_time=datetime.now()
        )
    
    @classmethod
    def from_csv_file(cls, file_path: Path, encoding: str = 'utf-8-sig', 
                      strict_validation: bool = False) -> List['Article']:
        """
        從 CSV 檔案批量載入 Article 實例，包含編碼 fallback
        
        Args:
            file_path: CSV 檔案路徑
            encoding: 優先編碼格式
            strict_validation: 是否啟用嚴格驗證
        
        Returns:
            Article 實例列表
        """
        articles = []
        encoding_fallbacks = ['utf-8-sig', 'utf-8', 'gbk', 'big5', 'cp1252']
        
        # 確保 encoding 在 fallback 列表第一位
        if encoding not in encoding_fallbacks:
            encoding_fallbacks.insert(0, encoding)
        elif encoding != encoding_fallbacks[0]:
            encoding_fallbacks.remove(encoding)
            encoding_fallbacks.insert(0, encoding)
        
        for attempt_encoding in encoding_fallbacks:
            try:
                with open(file_path, 'r', encoding=attempt_encoding, newline='') as csvfile:
                    reader = csv.DictReader(csvfile)
                    
                    for row_num, row in enumerate(reader, start=2):  # 從第2行開始計數
                        try:
                            article = cls.from_csv_row(row, strict_validation=strict_validation)
                            articles.append(article)
                        except ArticleValidationError as e:
                            logger.error(f"第 {row_num} 行驗證失敗: {e}")
                            if strict_validation:
                                raise
                            continue
                        except Exception as e:
                            logger.error(f"第 {row_num} 行解析失敗: {e}")
                            continue
                
                logger.info(f"成功載入 {len(articles)} 篇文章，使用編碼: {attempt_encoding}")
                return articles
                
            except UnicodeDecodeError:
                if attempt_encoding == encoding_fallbacks[-1]:
                    logger.error(f"所有編碼格式都無法讀取檔案: {file_path}")
                    raise
                logger.warning(f"編碼 {attempt_encoding} 失敗，嘗試下一個")
                continue
            except Exception as e:
                logger.error(f"讀取檔案失敗: {e}")
                raise
        
        return articles
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式，用於輸出和序列化"""
        result = {
            'id': self.id,
            'title': self.title,
            'url': self.url,
            'publish_time': self.publish_time.isoformat() if self.publish_time else None,
            'source': self.source,
        }
        
        # 添加 AI 分析結果 (如果存在)
        if self.relevance_score is not None:
            result['relevance_score'] = self.relevance_score
        if self.project_name:
            result['project_name'] = self.project_name
        if self.confidence:
            result['confidence'] = self.confidence
        if self.keywords:
            result['keywords'] = self.keywords
        if self.project_category:
            result['project_category'] = self.project_category
        if self.urgency_level:
            result['urgency_level'] = self.urgency_level
        if self.content:
            result['content'] = self.content[:500] + "..." if len(self.content) > 500 else self.content
        if self.analysis_result:
            result['analysis_result'] = self.analysis_result
        if self.discovery_time:
            result['discovery_time'] = self.discovery_time.isoformat()
            
        return result
    
    def is_high_relevance(self, threshold: float = 7.0) -> bool:
        """判斷是否為高相關性文章，用於 Step 2 篩選"""
        return (
            self.relevance_score is not None and 
            self.relevance_score >= threshold
        ) or (
            self.urgency_level in ['Breaking', 'Launch']
        )
    
    def __str__(self) -> str:
        project_info = f"[{self.project_name}]" if self.project_name else "[Unknown]"
        score_info = f"(Score: {self.relevance_score})" if self.relevance_score else ""
        return f"{project_info} {self.title[:50]}... {score_info}"


@dataclass
class ProcessingBatch:
    """
    批量處理數據結構
    用於管理 BatchProcessor 的批量操作
    """
    
    id: str
    articles: List[Article]
    batch_size: int
    processing_mode: str  # economy/balanced/precision
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"  # pending/processing/completed/failed
    
    def get_titles_for_analysis(self) -> List[str]:
        """獲取批次中所有文章標題，用於 AI 分析"""
        return [article.title for article in self.articles]
    
    def update_analysis_results(self, results: List[Dict[str, Any]]) -> None:
        """
        更新批次中文章的分析結果
        
        Args:
            results: AI 返回的分析結果列表，與 articles 順序對應
        """
        if len(results) != len(self.articles):
            raise ValueError(f"結果數量 ({len(results)}) 與文章數量 ({len(self.articles)}) 不匹配")
        
        for article, result in zip(self.articles, results):
            article.relevance_score = result.get('relevance_score')
            article.project_name = result.get('project_name')
            article.confidence = result.get('confidence')
            article.keywords = result.get('keywords', [])
            article.project_category = result.get('project_category')
            article.urgency_level = result.get('urgency_level')
            article.processing_status = "completed"