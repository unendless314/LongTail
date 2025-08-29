"""
Phase 6 數據來源抽象層

提供統一的資料讀取介面，支援：
- CSV 和 JSONL 格式
- 批量處理優化
- 編碼自動偵測和 fallback
- 資料驗證和錯誤處理
- 進度追蹤和檢查點恢復

設計原則：
- 僅信任確定性欄位，讓 AI 重新分析不可靠的 RSS 清洗結果
- 批量處理優化，減少記憶體佔用
- 容錯性處理，確保系統穩定性
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator, Union, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging
import json
import csv

from .models import Article, ArticleValidationError

logger = logging.getLogger(__name__)


@dataclass
class DataSourceConfig:
    """數據來源配置"""
    
    # 檔案處理
    encoding: str = 'utf-8-sig'           # 預設編碼
    encoding_fallbacks: List[str] = field(default_factory=lambda: [
        'utf-8-sig', 'utf-8', 'gbk', 'big5', 'cp1252'
    ])
    
    # 驗證設定
    strict_validation: bool = False        # 是否嚴格驗證
    skip_invalid_rows: bool = True         # 是否跳過無效行
    
    # 批量處理
    batch_size: int = 1000                # 批量讀取大小
    max_memory_mb: int = 500              # 最大記憶體使用
    
    # 進度和日誌
    progress_interval: int = 100           # 進度報告間隔
    enable_checkpoints: bool = True        # 是否啟用檢查點
    
    def __post_init__(self):
        """確保配置合法性"""
        if self.batch_size <= 0:
            self.batch_size = 1000
        if self.max_memory_mb <= 0:
            self.max_memory_mb = 500


@dataclass 
class DataSourceStats:
    """數據來源統計資訊"""
    
    total_rows: int = 0
    valid_articles: int = 0
    invalid_rows: int = 0
    processing_errors: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    encoding_used: Optional[str] = None
    
    @property
    def success_rate(self) -> float:
        """成功率計算"""
        if self.total_rows == 0:
            return 0.0
        return self.valid_articles / self.total_rows
    
    @property
    def processing_time(self) -> float:
        """處理時間（秒）"""
        if not self.start_time or not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()
    
    def log_summary(self) -> None:
        """記錄統計摘要"""
        logger.info(f"數據處理完成:")
        logger.info(f"  總行數: {self.total_rows}")
        logger.info(f"  有效文章: {self.valid_articles}")
        logger.info(f"  無效行數: {self.invalid_rows}")
        logger.info(f"  處理錯誤: {self.processing_errors}")
        logger.info(f"  成功率: {self.success_rate:.2%}")
        logger.info(f"  處理時間: {self.processing_time:.2f}秒")
        logger.info(f"  使用編碼: {self.encoding_used}")


class DataSource(ABC):
    """
    資料來源抽象基類
    
    定義統一的資料讀取介面，支援不同格式的資料來源
    """
    
    def __init__(self, file_path: Path, config: Optional[DataSourceConfig] = None):
        self.file_path = Path(file_path)
        self.config = config or DataSourceConfig()
        self.stats = DataSourceStats()
        self._validate_file()
    
    def _validate_file(self) -> None:
        """驗證檔案存在和格式"""
        if not self.file_path.exists():
            raise FileNotFoundError(f"資料檔案不存在: {self.file_path}")
        
        if not self.file_path.is_file():
            raise ValueError(f"路徑不是檔案: {self.file_path}")
        
        if self.file_path.stat().st_size == 0:
            raise ValueError(f"檔案為空: {self.file_path}")
    
    @abstractmethod
    def get_expected_extension(self) -> str:
        """取得期望的檔案副檔名"""
        pass
    
    @abstractmethod
    def _read_raw_data(self) -> Iterator[Dict[str, Any]]:
        """讀取原始資料（由子類實作）"""
        pass
    
    def _process_row(self, row: Dict[str, Any], row_number: int) -> Optional[Article]:
        """
        處理單一資料行
        
        Args:
            row: 原始資料行
            row_number: 行號（用於錯誤報告）
            
        Returns:
            Article 實例或 None（如果處理失敗）
        """
        try:
            article = Article.from_csv_row(
                row, 
                strict_validation=self.config.strict_validation
            )
            return article
            
        except ArticleValidationError as e:
            self.stats.invalid_rows += 1
            
            if self.config.strict_validation:
                logger.error(f"第 {row_number} 行嚴格驗證失敗: {e}")
                raise
            else:
                logger.warning(f"第 {row_number} 行驗證警告: {e}")
                return None
                
        except Exception as e:
            self.stats.processing_errors += 1
            logger.error(f"第 {row_number} 行處理失敗: {e}")
            
            if not self.config.skip_invalid_rows:
                raise
            return None
    
    def load_all(self, max_rows: Optional[int] = None) -> List[Article]:
        """
        載入所有文章資料（或指定最大行數）
        
        Args:
            max_rows: 最大載入行數，None 表示載入所有資料
            
        Returns:
            Article 列表
        """
        logger.info(f"開始載入資料: {self.file_path}")
        if max_rows:
            logger.info(f"最大載入行數: {max_rows}")
        
        self.stats.start_time = datetime.now()
        articles = []
        row_number = 0
        
        try:
            for row in self._read_raw_data():
                row_number += 1
                self.stats.total_rows += 1
                
                # 處理單行資料
                article = self._process_row(row, row_number)
                if article:
                    articles.append(article)
                    self.stats.valid_articles += 1
                
                # 進度報告
                if row_number % self.config.progress_interval == 0:
                    logger.info(f"已處理 {row_number} 行，有效文章 {self.stats.valid_articles} 篇")
                
                # 最大行數控制
                if max_rows and len(articles) >= max_rows:
                    logger.info(f"達到最大載入數量 {max_rows}，停止載入")
                    break
            
            self.stats.end_time = datetime.now()
            self.stats.log_summary()
            
            return articles
            
        except Exception as e:
            self.stats.end_time = datetime.now()
            logger.error(f"載入資料失敗: {e}")
            raise
    
    def load_batches(self, batch_size: Optional[int] = None) -> Iterator[List[Article]]:
        """
        分批載入文章資料（記憶體友好）
        
        Args:
            batch_size: 批量大小（覆蓋配置）
            
        Yields:
            Article 列表批次
        """
        effective_batch_size = batch_size or self.config.batch_size
        logger.info(f"開始分批載入資料: {self.file_path}，批量大小: {effective_batch_size}")
        
        self.stats.start_time = datetime.now()
        current_batch = []
        row_number = 0
        
        try:
            for row in self._read_raw_data():
                row_number += 1
                self.stats.total_rows += 1
                
                article = self._process_row(row, row_number)
                if article:
                    current_batch.append(article)
                    self.stats.valid_articles += 1
                
                # 達到批量大小，輸出批次
                if len(current_batch) >= effective_batch_size:
                    logger.debug(f"輸出批次: {len(current_batch)} 篇文章")
                    yield current_batch
                    current_batch = []
                
                # 進度報告
                if row_number % self.config.progress_interval == 0:
                    logger.info(f"已處理 {row_number} 行，有效文章 {self.stats.valid_articles} 篇")
            
            # 處理最後一批
            if current_batch:
                logger.debug(f"輸出最後批次: {len(current_batch)} 篇文章")
                yield current_batch
            
            self.stats.end_time = datetime.now()
            self.stats.log_summary()
            
        except Exception as e:
            self.stats.end_time = datetime.now()
            logger.error(f"分批載入失敗: {e}")
            raise
    
    def get_stats(self) -> DataSourceStats:
        """取得統計資訊"""
        return self.stats
    
    def validate_format(self) -> bool:
        """
        驗證檔案格式是否符合預期
        
        Returns:
            是否為有效格式
        """
        expected_ext = self.get_expected_extension()
        actual_ext = self.file_path.suffix.lower()
        
        if actual_ext != expected_ext:
            logger.warning(f"檔案副檔名不符: 期望 {expected_ext}, 實際 {actual_ext}")
            return False
        
        return True
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}({self.file_path})"
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(file_path='{self.file_path}', config={self.config})"


class DataSourceFactory:
    """資料來源工廠類別"""
    
    @staticmethod
    def create_data_source(file_path: Union[str, Path], 
                          config: Optional[DataSourceConfig] = None) -> DataSource:
        """
        根據檔案類型創建對應的資料來源
        
        Args:
            file_path: 檔案路徑
            config: 資料來源配置
            
        Returns:
            DataSource 實例
            
        Raises:
            ValueError: 不支援的檔案格式
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        
        if extension == '.csv':
            from .csv_data_source import CSVDataSource
            return CSVDataSource(path, config)
        elif extension == '.jsonl':
            from .jsonl_data_source import JSONLDataSource  
            return JSONLDataSource(path, config)
        else:
            raise ValueError(f"不支援的檔案格式: {extension}")
    
    @staticmethod
    def get_supported_extensions() -> List[str]:
        """取得支援的檔案副檔名"""
        return ['.csv', '.jsonl']