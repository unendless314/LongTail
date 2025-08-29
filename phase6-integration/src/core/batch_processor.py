"""
Phase 6 批量處理核心

實現智能批量處理機制，優化 API 成本：
- 動態批量大小調節
- 批量進度追蹤
- 記憶體使用控制
- 錯誤處理和恢復
- 統計和效能監控

設計目標：
- 節省 60-80% API 成本
- 支援 economy/balanced/precision 三種模式
- 完整的容錯和檢查點機制
"""

import math
import time
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional, Iterator, Callable, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

from .models import Article, ProcessingBatch
from .data_source import DataSource

logger = logging.getLogger(__name__)


class ProcessingMode(Enum):
    """處理模式枚舉"""
    ECONOMY = "economy"      # 最大批量，最低成本，中等精度
    BALANCED = "balanced"    # 平衡批量，最佳性價比
    PRECISION = "precision"  # 小批量，最高成本，超高精度


@dataclass
class BatchProcessorConfig:
    """BatchProcessor 配置"""
    
    # 批量處理設定
    processing_mode: ProcessingMode = ProcessingMode.BALANCED
    base_batch_size: int = 20            # 基礎批量大小
    min_batch_size: int = 1              # 最小批量大小
    max_batch_size: int = 100            # 最大批量大小
    
    # 動態調節設定
    enable_dynamic_sizing: bool = True    # 啟用動態批量調節
    success_rate_threshold: float = 0.95 # 成功率閾值
    adjustment_factor: float = 1.2       # 調節係數
    
    # 記憶體和效能
    max_concurrent_batches: int = 3       # 最大並發批次數
    memory_limit_mb: int = 1000          # 記憶體限制
    processing_timeout_seconds: int = 300 # 單批處理超時
    
    # 進度和檢查點
    enable_checkpoints: bool = True       # 啟用檢查點
    checkpoint_interval: int = 10         # 檢查點間隔（批次數）
    progress_callback: Optional[Callable] = None  # 進度回調函數
    
    def __post_init__(self):
        """配置驗證和初始化"""
        # 儲存原始設定值
        original_batch_size = self.base_batch_size
        original_min_size = self.min_batch_size
        original_max_size = self.max_batch_size
        
        # 根據處理模式設置預設值（僅當使用預設值時）
        mode_configs = {
            ProcessingMode.ECONOMY: {
                'base_batch_size': 50,
                'min_batch_size': 10,
                'max_batch_size': 100
            },
            ProcessingMode.BALANCED: {
                'base_batch_size': 20,
                'min_batch_size': 5,
                'max_batch_size': 50
            },
            ProcessingMode.PRECISION: {
                'base_batch_size': 1,
                'min_batch_size': 1,
                'max_batch_size': 5
            }
        }
        
        # 只有在使用預設值時才應用模式配置
        if self.processing_mode in mode_configs:
            config = mode_configs[self.processing_mode]
            
            # 檢查是否手動設定了批量大小
            if original_batch_size == 20 and self.processing_mode != ProcessingMode.BALANCED:
                self.base_batch_size = config['base_batch_size']
            if original_min_size == 1 and self.processing_mode != ProcessingMode.PRECISION:
                self.min_batch_size = config['min_batch_size']
            if original_max_size == 100:
                self.max_batch_size = config['max_batch_size']


@dataclass
class BatchProcessorStats:
    """批量處理統計資訊"""
    
    total_articles: int = 0
    total_batches: int = 0
    successful_batches: int = 0
    failed_batches: int = 0
    total_processing_time: float = 0.0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    
    # 動態調節統計
    batch_size_history: List[int] = field(default_factory=list)
    success_rate_history: List[float] = field(default_factory=list)
    processing_time_history: List[float] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """整體成功率"""
        if self.total_batches == 0:
            return 0.0
        return self.successful_batches / self.total_batches
    
    @property
    def average_batch_size(self) -> float:
        """平均批量大小"""
        if not self.batch_size_history:
            return 0.0
        return sum(self.batch_size_history) / len(self.batch_size_history)
    
    @property
    def average_processing_time(self) -> float:
        """平均處理時間"""
        if not self.processing_time_history:
            return 0.0
        return sum(self.processing_time_history) / len(self.processing_time_history)
    
    @property
    def articles_per_second(self) -> float:
        """處理速度（篇/秒）"""
        if self.total_processing_time == 0:
            return 0.0
        return self.total_articles / self.total_processing_time
    
    def log_summary(self) -> None:
        """記錄統計摘要"""
        logger.info("批量處理統計摘要:")
        logger.info(f"  總文章數: {self.total_articles}")
        logger.info(f"  總批次數: {self.total_batches}")
        logger.info(f"  成功率: {self.success_rate:.2%}")
        logger.info(f"  平均批量大小: {self.average_batch_size:.1f}")
        logger.info(f"  總處理時間: {self.total_processing_time:.2f}秒")
        logger.info(f"  處理速度: {self.articles_per_second:.2f} 篇/秒")


class BatchProcessor:
    """
    批量處理器核心類別
    
    負責將文章資料組織成批次，並提供統一的批量處理介面
    支援動態批量大小調節，以優化成本和效能
    """
    
    def __init__(self, config: Optional[BatchProcessorConfig] = None):
        self.config = config or BatchProcessorConfig()
        self.stats = BatchProcessorStats()
        self.current_batch_size = self.config.base_batch_size
        self._batch_id_counter = 0
        self._checkpoints_dir = Path("data/checkpoints")
        self._checkpoints_dir.mkdir(parents=True, exist_ok=True)
    
    def _generate_batch_id(self) -> str:
        """生成唯一的批次 ID"""
        self._batch_id_counter += 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"batch_{timestamp}_{self._batch_id_counter:04d}"
    
    def _adjust_batch_size(self, success_rate: float, processing_time: float) -> None:
        """
        根據成功率和處理時間動態調節批量大小
        
        Args:
            success_rate: 當前批次成功率
            processing_time: 處理時間
        """
        if not self.config.enable_dynamic_sizing:
            return
        
        old_size = self.current_batch_size
        
        # 基於成功率調節
        if success_rate >= self.config.success_rate_threshold:
            # 成功率高，可以增加批量大小
            self.current_batch_size = min(
                int(self.current_batch_size * self.config.adjustment_factor),
                self.config.max_batch_size
            )
        else:
            # 成功率低，減少批量大小
            self.current_batch_size = max(
                int(self.current_batch_size / self.config.adjustment_factor),
                self.config.min_batch_size
            )
        
        # 基於處理時間的額外調節
        if processing_time > self.config.processing_timeout_seconds * 0.8:
            # 接近超時，保守降低批量大小
            self.current_batch_size = max(
                self.current_batch_size - 1,
                self.config.min_batch_size
            )
        
        if old_size != self.current_batch_size:
            logger.info(f"動態調節批量大小: {old_size} → {self.current_batch_size} "
                       f"(成功率: {success_rate:.2%}, 處理時間: {processing_time:.2f}s)")
    
    def _save_checkpoint(self, batch: ProcessingBatch, batch_index: int) -> None:
        """保存檢查點"""
        if not self.config.enable_checkpoints:
            return
        
        checkpoint_data = {
            'batch_id': batch.id,
            'batch_index': batch_index,
            'batch_size': len(batch.articles),
            'processing_mode': batch.processing_mode,
            'timestamp': datetime.now().isoformat(),
            'stats': {
                'total_batches': self.stats.total_batches,
                'successful_batches': self.stats.successful_batches,
                'total_articles': self.stats.total_articles
            }
        }
        
        checkpoint_file = self._checkpoints_dir / f"batch_processor_{batch.id}.json"
        
        try:
            import json
            with open(checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f, ensure_ascii=False, indent=2)
            logger.debug(f"檢查點已保存: {checkpoint_file}")
        except Exception as e:
            logger.warning(f"保存檢查點失敗: {e}")
    
    def create_batches_from_articles(self, articles: List[Article]) -> Iterator[ProcessingBatch]:
        """
        從文章列表創建處理批次
        
        Args:
            articles: 文章列表
            
        Yields:
            ProcessingBatch 實例
        """
        if not articles:
            logger.warning("文章列表為空，無法創建批次")
            return
        
        logger.info(f"開始創建批次: {len(articles)} 篇文章")
        self.stats.start_time = datetime.now()
        self.stats.total_articles = len(articles)
        
        batch_index = 0
        current_pos = 0
        
        while current_pos < len(articles):
            # 確定當前批次大小
            remaining_articles = len(articles) - current_pos
            actual_batch_size = min(self.current_batch_size, remaining_articles)
            
            # 創建批次
            batch_articles = articles[current_pos:current_pos + actual_batch_size]
            batch = ProcessingBatch(
                id=self._generate_batch_id(),
                articles=batch_articles,
                batch_size=actual_batch_size,
                processing_mode=self.config.processing_mode.value
            )
            
            # 更新統計
            self.stats.total_batches += 1
            self.stats.batch_size_history.append(actual_batch_size)
            
            # 保存檢查點
            if batch_index % self.config.checkpoint_interval == 0:
                self._save_checkpoint(batch, batch_index)
            
            # 進度回調
            if self.config.progress_callback:
                progress = (current_pos + actual_batch_size) / len(articles)
                self.config.progress_callback(batch_index, progress, batch)
            
            logger.debug(f"創建批次 {batch.id}: {actual_batch_size} 篇文章")
            
            yield batch
            
            current_pos += actual_batch_size
            batch_index += 1
        
        self.stats.end_time = datetime.now()
        logger.info(f"批次創建完成: 總共 {self.stats.total_batches} 個批次")
    
    def create_batches_from_data_source(self, data_source: DataSource) -> Iterator[ProcessingBatch]:
        """
        從資料來源創建處理批次（記憶體友好）
        
        Args:
            data_source: 資料來源
            
        Yields:
            ProcessingBatch 實例
        """
        logger.info(f"開始從資料來源創建批次: {data_source}")
        self.stats.start_time = datetime.now()
        
        batch_index = 0
        
        # 直接控制批量大小，而不是依賴 DataSource 的批量大小
        current_batch_articles = []
        
        for article_batch in data_source.load_batches(batch_size=self.current_batch_size):
            if not article_batch:
                continue
            
            for article in article_batch:
                current_batch_articles.append(article)
                
                # 當達到目標批量大小時創建批次
                if len(current_batch_articles) >= self.current_batch_size:
                    batch = ProcessingBatch(
                        id=self._generate_batch_id(),
                        articles=current_batch_articles.copy(),
                        batch_size=len(current_batch_articles),
                        processing_mode=self.config.processing_mode.value
                    )
                    
                    # 更新統計
                    self.stats.total_batches += 1
                    self.stats.total_articles += len(current_batch_articles)
                    self.stats.batch_size_history.append(len(current_batch_articles))
                    
                    # 保存檢查點
                    if batch_index % self.config.checkpoint_interval == 0:
                        self._save_checkpoint(batch, batch_index)
                    
                    # 進度回調
                    if self.config.progress_callback:
                        self.config.progress_callback(batch_index, None, batch)
                    
                    logger.debug(f"創建批次 {batch.id}: {len(current_batch_articles)} 篇文章")
                    
                    yield batch
                    batch_index += 1
                    current_batch_articles = []
        
        # 處理剩餘文章
        if current_batch_articles:
            batch = ProcessingBatch(
                id=self._generate_batch_id(),
                articles=current_batch_articles,
                batch_size=len(current_batch_articles),
                processing_mode=self.config.processing_mode.value
            )
            
            self.stats.total_batches += 1
            self.stats.total_articles += len(current_batch_articles)
            self.stats.batch_size_history.append(len(current_batch_articles))
            
            logger.debug(f"創建最後批次 {batch.id}: {len(current_batch_articles)} 篇文章")
            yield batch
        
        self.stats.end_time = datetime.now()
        logger.info(f"批次創建完成: 總共 {self.stats.total_batches} 個批次")
    
    def process_batch(self, batch: ProcessingBatch, 
                     processor_func: Callable[[ProcessingBatch], bool]) -> bool:
        """
        處理單個批次
        
        Args:
            batch: 要處理的批次
            processor_func: 處理函數，接收批次並返回是否成功
            
        Returns:
            處理是否成功
        """
        logger.info(f"開始處理批次 {batch.id}: {batch.batch_size} 篇文章")
        start_time = time.time()
        
        try:
            # 更新批次狀態
            batch.status = "processing"
            
            # 執行處理函數
            success = processor_func(batch)
            
            # 計算處理時間
            processing_time = time.time() - start_time
            self.stats.processing_time_history.append(processing_time)
            self.stats.total_processing_time += processing_time
            
            # 更新統計
            if success:
                self.stats.successful_batches += 1
                batch.status = "completed"
                logger.info(f"批次 {batch.id} 處理成功，耗時 {processing_time:.2f}秒")
            else:
                self.stats.failed_batches += 1
                batch.status = "failed"
                logger.warning(f"批次 {batch.id} 處理失敗，耗時 {processing_time:.2f}秒")
            
            # 動態調節批量大小
            success_rate = 1.0 if success else 0.0
            self._adjust_batch_size(success_rate, processing_time)
            
            return success
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.stats.failed_batches += 1
            self.stats.processing_time_history.append(processing_time)
            self.stats.total_processing_time += processing_time
            batch.status = "failed"
            
            logger.error(f"批次 {batch.id} 處理異常: {e}")
            
            # 異常情況下保守調節
            self._adjust_batch_size(0.0, processing_time)
            
            return False
    
    def get_stats(self) -> BatchProcessorStats:
        """取得處理統計"""
        return self.stats
    
    def get_current_batch_size(self) -> int:
        """取得當前批量大小"""
        return self.current_batch_size
    
    def reset_stats(self) -> None:
        """重置統計資訊"""
        self.stats = BatchProcessorStats()
        logger.info("批量處理統計已重置")
    
    def __str__(self) -> str:
        return f"BatchProcessor(mode={self.config.processing_mode.value}, batch_size={self.current_batch_size})"
    
    def __repr__(self) -> str:
        return (f"BatchProcessor(processing_mode={self.config.processing_mode}, "
               f"current_batch_size={self.current_batch_size}, "
               f"total_batches={self.stats.total_batches})")


# 便利函數
def create_batch_processor(mode: str = "balanced", 
                          base_batch_size: Optional[int] = None,
                          enable_dynamic_sizing: bool = True) -> BatchProcessor:
    """
    便利函數：創建批量處理器
    
    Args:
        mode: 處理模式 (economy/balanced/precision)
        base_batch_size: 基礎批量大小（可選）
        enable_dynamic_sizing: 是否啟用動態調節
        
    Returns:
        BatchProcessor 實例
    """
    try:
        processing_mode = ProcessingMode(mode)
    except ValueError:
        logger.warning(f"無效的處理模式: {mode}，使用預設 balanced")
        processing_mode = ProcessingMode.BALANCED
    
    config = BatchProcessorConfig(
        processing_mode=processing_mode,
        enable_dynamic_sizing=enable_dynamic_sizing
    )
    
    if base_batch_size is not None:
        config.base_batch_size = base_batch_size
        config._manual_batch_size = True  # 標記為手動設定
    
    return BatchProcessor(config)