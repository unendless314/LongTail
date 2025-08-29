"""
DataSource 和 CSVDataSource 測試
"""

import pytest
from pathlib import Path
import tempfile
import csv

from src.core.data_source import DataSource, DataSourceConfig, DataSourceFactory
from src.core.csv_data_source import CSVDataSource


class TestDataSourceConfig:
    """DataSourceConfig 測試"""
    
    def test_default_config(self):
        """測試預設配置"""
        config = DataSourceConfig()
        
        assert config.encoding == 'utf-8-sig'
        assert 'utf-8' in config.encoding_fallbacks
        assert config.strict_validation is False
        assert config.batch_size == 1000
        
    def test_config_validation(self):
        """測試配置驗證"""
        # 無效批量大小應被修正
        config = DataSourceConfig(batch_size=-1)
        assert config.batch_size == 1000
        
        config = DataSourceConfig(max_memory_mb=0)
        assert config.max_memory_mb == 500


class TestCSVDataSource:
    """CSVDataSource 測試"""
    
    def test_csv_data_source_creation(self):
        """測試 CSVDataSource 創建"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        assert source.file_path == csv_path
        assert source.get_expected_extension() == '.csv'
        assert source.validate_format() is True
    
    def test_column_info(self):
        """測試欄位資訊獲取"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        column_info = source.get_column_info()
        
        assert column_info['total_columns'] == 9
        assert '文章標題' in column_info['columns']
        assert '文章URL' in column_info['columns']
        assert column_info['required_fields_present'] is True
    
    def test_preview_data(self):
        """測試資料預覽"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        preview = source.preview_data(3)
        
        assert len(preview) == 3
        assert '文章標題' in preview[0]
        assert 'MetaMask' in preview[0]['文章標題']
    
    def test_data_quality_validation(self):
        """測試資料品質驗證"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        quality_report = source.validate_data_quality()
        
        assert quality_report['total_rows'] == 5
        assert quality_report['data_quality_score'] > 0.8  # 應該有高品質
        assert len(quality_report['sample_data']) <= 5
    
    def test_load_all(self):
        """測試載入所有資料"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        articles = source.load_all()
        
        assert len(articles) == 5
        assert source.get_stats().success_rate == 1.0
        assert source.get_stats().valid_articles == 5
    
    def test_load_all_with_limit(self):
        """測試限制載入數量"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        articles = source.load_all(max_rows=3)
        
        assert len(articles) == 3
        assert articles[0].id == 3436  # 第一筆資料
    
    def test_load_batches(self):
        """測試分批載入"""
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        batches = list(source.load_batches(batch_size=2))
        
        assert len(batches) == 3  # 5 篇文章，批量大小 2，應該有 3 批
        assert len(batches[0]) == 2  # 第一批 2 篇
        assert len(batches[1]) == 2  # 第二批 2 篇  
        assert len(batches[2]) == 1  # 第三批 1 篇


class TestDataSourceFactory:
    """DataSourceFactory 測試"""
    
    def test_create_csv_source(self):
        """測試創建 CSV 資料來源"""
        csv_path = "data/input/examples/sample_articles.csv"
        source = DataSourceFactory.create_data_source(csv_path)
        
        assert isinstance(source, CSVDataSource)
        assert source.get_expected_extension() == '.csv'
    
    def test_unsupported_format(self):
        """測試不支援的格式"""
        with pytest.raises(ValueError, match="不支援的檔案格式"):
            DataSourceFactory.create_data_source("test.txt")
    
    def test_supported_extensions(self):
        """測試支援的副檔名"""
        extensions = DataSourceFactory.get_supported_extensions()
        
        assert '.csv' in extensions
        assert '.jsonl' in extensions


class TestEncodingFallback:
    """編碼 fallback 測試"""
    
    def test_utf8_encoding(self):
        """測試 UTF-8 編碼處理"""
        # 使用現有的 UTF-8 檔案
        csv_path = Path("data/input/examples/sample_articles.csv")
        source = CSVDataSource(csv_path)
        
        articles = source.load_all()
        
        assert len(articles) > 0
        assert source.get_stats().encoding_used in ['utf-8-sig', 'utf-8']
    
    def test_invalid_file(self):
        """測試無效檔案處理"""
        with pytest.raises(FileNotFoundError):
            CSVDataSource(Path("nonexistent.csv"))


if __name__ == "__main__":
    pytest.main([__file__])