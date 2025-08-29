"""
BatchProcessor 測試
"""

import pytest
from datetime import datetime
from pathlib import Path

from src.core.batch_processor import (
    BatchProcessor, BatchProcessorConfig, ProcessingMode,
    create_batch_processor
)
from src.core.models import Article, ProcessingBatch
from src.core.csv_data_source import CSVDataSource


class TestBatchProcessorConfig:
    """BatchProcessorConfig 測試"""
    
    def test_default_config(self):
        """測試預設配置"""
        config = BatchProcessorConfig()
        
        assert config.processing_mode == ProcessingMode.BALANCED
        assert config.base_batch_size == 20
        assert config.enable_dynamic_sizing is True
    
    def test_economy_mode_config(self):
        """測試經濟模式配置"""
        config = BatchProcessorConfig(processing_mode=ProcessingMode.ECONOMY)
        
        assert config.base_batch_size == 50
        assert config.max_batch_size == 100
    
    def test_precision_mode_config(self):
        """測試精確模式配置"""
        config = BatchProcessorConfig(processing_mode=ProcessingMode.PRECISION)
        
        assert config.base_batch_size == 1
        assert config.max_batch_size == 5


class TestBatchProcessor:
    """BatchProcessor 測試"""
    
    def test_batch_processor_creation(self):
        """測試 BatchProcessor 創建"""
        processor = BatchProcessor()
        
        assert processor.config.processing_mode == ProcessingMode.BALANCED
        assert processor.current_batch_size == 20
        assert processor.stats.total_batches == 0
    
    def test_create_batches_from_articles(self):
        """測試從文章創建批次"""
        # 創建測試文章
        articles = []
        for i in range(7):  # 7 篇文章
            article = Article(
                id=i + 1,
                title=f"Test Article {i + 1}",
                url=f"https://example.com/article-{i + 1}",
                publish_time=datetime.now(),
                source="Test Source"
            )
            articles.append(article)
        
        # 創建處理器（批量大小設為3）
        config = BatchProcessorConfig(base_batch_size=3)
        processor = BatchProcessor(config)
        
        batches = list(processor.create_batches_from_articles(articles))
        
        # 應該創建 3 個批次：3, 3, 1
        assert len(batches) == 3
        assert batches[0].batch_size == 3
        assert batches[1].batch_size == 3
        assert batches[2].batch_size == 1
        
        # 檢查統計
        assert processor.stats.total_batches == 3
        assert processor.stats.total_articles == 7
    
    def test_create_batches_from_data_source(self):
        """測試從資料來源創建批次"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        data_source = CSVDataSource(csv_path)
        
        config = BatchProcessorConfig(base_batch_size=2)
        processor = BatchProcessor(config)
        
        batches = list(processor.create_batches_from_data_source(data_source))
        
        # 5 篇文章，批量大小 2，應該有 3 個批次
        assert len(batches) >= 2
        assert processor.stats.total_articles == 5
        
        # 檢查批次內容
        first_batch = batches[0]
        assert first_batch.batch_size <= 2
        assert len(first_batch.articles) <= 2
    
    def test_process_batch_success(self):
        """測試批次處理成功"""
        # 創建測試批次
        articles = [
            Article(id=1, title="Test", url="https://example.com",
                   publish_time=datetime.now(), source="Test")
        ]
        batch = ProcessingBatch(
            id="test_batch",
            articles=articles,
            batch_size=1,
            processing_mode="balanced"
        )
        
        processor = BatchProcessor()
        
        # 模擬成功的處理函數
        def mock_processor(batch):
            batch.status = "completed"
            return True
        
        success = processor.process_batch(batch, mock_processor)
        
        assert success is True
        assert batch.status == "completed"
        assert processor.stats.successful_batches == 1
    
    def test_process_batch_failure(self):
        """測試批次處理失敗"""
        articles = [
            Article(id=1, title="Test", url="https://example.com",
                   publish_time=datetime.now(), source="Test")
        ]
        batch = ProcessingBatch(
            id="test_batch",
            articles=articles,
            batch_size=1,
            processing_mode="balanced"
        )
        
        processor = BatchProcessor()
        
        # 模擬失敗的處理函數
        def mock_processor(batch):
            return False
        
        success = processor.process_batch(batch, mock_processor)
        
        assert success is False
        assert batch.status == "failed"
        assert processor.stats.failed_batches == 1
    
    def test_dynamic_batch_size_adjustment(self):
        """測試動態批量大小調節"""
        config = BatchProcessorConfig(
            base_batch_size=10,
            min_batch_size=5,
            max_batch_size=20,
            enable_dynamic_sizing=True
        )
        processor = BatchProcessor(config)
        
        initial_size = processor.current_batch_size
        
        # 模擬高成功率，應該增加批量大小
        processor._adjust_batch_size(success_rate=0.98, processing_time=10.0)
        increased_size = processor.current_batch_size
        assert increased_size > initial_size
        
        # 重置到初始大小以測試減少
        processor.current_batch_size = initial_size
        
        # 模擬低成功率，應該減少批量大小
        processor._adjust_batch_size(success_rate=0.5, processing_time=10.0)
        assert processor.current_batch_size < initial_size
    
    def test_stats_calculation(self):
        """測試統計計算"""
        processor = BatchProcessor()
        
        # 模擬一些處理歷史
        processor.stats.total_articles = 100
        processor.stats.total_batches = 5
        processor.stats.successful_batches = 4
        processor.stats.batch_size_history = [20, 20, 20, 20, 20]
        processor.stats.processing_time_history = [10.0, 12.0, 8.0, 15.0, 11.0]
        processor.stats.total_processing_time = sum(processor.stats.processing_time_history)
        
        stats = processor.get_stats()
        
        assert stats.success_rate == 0.8  # 4/5
        assert stats.average_batch_size == 20.0
        assert stats.average_processing_time == 11.2  # (10+12+8+15+11)/5
        assert stats.articles_per_second > 0


class TestConvenienceFunctions:
    """便利函數測試"""
    
    def test_create_batch_processor_default(self):
        """測試預設批量處理器創建"""
        processor = create_batch_processor()
        
        assert processor.config.processing_mode == ProcessingMode.BALANCED
        assert processor.current_batch_size == 20
    
    def test_create_batch_processor_economy(self):
        """測試經濟模式批量處理器"""
        processor = create_batch_processor(mode="economy")
        
        assert processor.config.processing_mode == ProcessingMode.ECONOMY
        assert processor.current_batch_size == 50
    
    def test_create_batch_processor_custom_size(self):
        """測試自訂批量大小"""
        processor = create_batch_processor(
            mode="balanced",
            base_batch_size=15,
            enable_dynamic_sizing=False
        )
        
        assert processor.current_batch_size == 15
        assert processor.config.enable_dynamic_sizing is False
    
    def test_create_batch_processor_invalid_mode(self):
        """測試無效模式處理"""
        processor = create_batch_processor(mode="invalid_mode")
        
        # 應該降級到預設模式
        assert processor.config.processing_mode == ProcessingMode.BALANCED


if __name__ == "__main__":
    pytest.main([__file__])