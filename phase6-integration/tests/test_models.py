"""
Article 模型和驗證機制測試
"""

import pytest
from datetime import datetime
from pathlib import Path
import tempfile
import csv

from src.core.models import Article, ArticleValidationError, ProcessingBatch


class TestArticleValidation:
    """Article 驗證機制測試"""
    
    def test_validate_url_valid(self):
        """測試有效 URL 驗證"""
        valid_urls = [
            "https://example.com",
            "http://test.org/article",
            "https://subdomain.example.com/path?param=value"
        ]
        
        for url in valid_urls:
            assert Article.validate_url(url), f"URL 應該有效: {url}"
    
    def test_validate_url_invalid(self):
        """測試無效 URL 驗證"""
        invalid_urls = [
            "",
            "   ",
            "not-a-url",
            "ftp://example.com",
            "javascript:alert(1)",
            "example.com",  # 缺少 scheme
        ]
        
        for url in invalid_urls:
            assert not Article.validate_url(url), f"URL 應該無效: {url}"
    
    def test_validate_id_valid(self):
        """測試有效 ID 驗證"""
        assert Article.validate_id(123) == 123
        assert Article.validate_id("456") == 456
        assert Article.validate_id("  789  ") == 789
    
    def test_validate_id_invalid(self):
        """測試無效 ID 驗證"""
        invalid_ids = [0, -1, "abc", "", "  ", None, []]
        
        for id_val in invalid_ids:
            with pytest.raises(ArticleValidationError) as exc_info:
                Article.validate_id(id_val)
            assert "ID" in str(exc_info.value)
    
    def test_parse_datetime_various_formats(self):
        """測試各種時間格式解析"""
        test_cases = [
            ("2025-08-28 10:09", "2025-08-28 10:09:00"),
            ("2025-08-28", "2025-08-28 00:00:00"),
            ("2025/08/28 15:30", "2025-08-28 15:30:00"),
            ("08/28/2025", "2025-08-28 00:00:00"),
        ]
        
        for input_str, expected in test_cases:
            result = Article.parse_datetime(input_str, "測試欄位")
            expected_dt = datetime.strptime(expected, "%Y-%m-%d %H:%M:%S")
            assert result == expected_dt, f"時間解析失敗: {input_str}"
    
    def test_parse_datetime_invalid_fallback(self):
        """測試無效時間格式的 fallback 機制"""
        before_parse = datetime.now()
        result = Article.parse_datetime("invalid-date", "測試欄位")
        after_parse = datetime.now()
        
        # 應該回傳當前時間
        assert before_parse <= result <= after_parse
    
    def test_validate_required_field(self):
        """測試必填欄位驗證"""
        # 有效值
        assert Article.validate_required_field("  test  ", "測試") == "test"
        assert Article.validate_required_field("文章標題", "標題") == "文章標題"
        
        # 無效值
        invalid_values = ["", "   ", None]
        for val in invalid_values:
            with pytest.raises(ArticleValidationError):
                Article.validate_required_field(val, "測試欄位")


class TestArticleCreation:
    """Article 實例創建測試"""
    
    def test_from_csv_row_valid_data(self):
        """測試有效 CSV 數據創建 Article"""
        row = {
            'ID': '123',
            '項目名稱': 'TestProject',  # 應被忽略
            '信心度': 'high',           # 應被忽略  
            '關鍵詞': 'test,crypto',    # 應被忽略
            '發現時間': '2025-08-28 10:00',  # 應被忽略
            '文章標題': 'Test Article Title',
            '文章URL': 'https://example.com/article',
            '發布時間': '2025-08-27 15:16',
            '來源': 'Test Source'
        }
        
        article = Article.from_csv_row(row, strict_validation=True)
        
        assert article.id == 123
        assert article.title == "Test Article Title"
        assert article.url == "https://example.com/article"
        assert article.source == "Test Source"
        assert article.publish_time.year == 2025
        assert article.publish_time.month == 8
        assert article.publish_time.day == 27
        
        # RSS 清洗結果應被忽略，AI 重新分析
        assert article.project_name is None
        assert article.confidence is None
        assert article.keywords is None
    
    def test_from_csv_row_invalid_data_strict(self):
        """測試嚴格模式下的無效數據"""
        row = {
            'ID': 'invalid',
            '文章標題': '',
            '文章URL': 'not-a-url',
            '發布時間': '2025-08-27 15:16',
            '來源': 'Test Source'
        }
        
        with pytest.raises(ArticleValidationError):
            Article.from_csv_row(row, strict_validation=True)
    
    def test_from_csv_row_invalid_data_lenient(self):
        """測試寬鬆模式下的無效數據"""
        row = {
            'ID': 'invalid',
            '文章標題': '',
            '文章URL': 'not-a-url', 
            '發布時間': '2025-08-27 15:16',
            '來源': 'Test Source'
        }
        
        article = Article.from_csv_row(row, strict_validation=False)
        
        # 應使用預設值
        assert article.id == 0
        assert "無標題_" in article.title
        assert article.url == "https://example.com/invalid"
        assert article.source == "Test Source"


class TestCSVFileLoading:
    """CSV 檔案載入測試"""
    
    def test_from_csv_file_encoding_fallback(self):
        """測試 CSV 編碼 fallback 機制"""
        # 創建測試 CSV 檔案 (UTF-8)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', 
                                       encoding='utf-8', delete=False) as f:
            writer = csv.writer(f)
            writer.writerow(['ID', '項目名稱', '信心度', '關鍵詞', '發現時間', 
                           '文章標題', '文章URL', '發布時間', '來源'])
            writer.writerow(['1', 'Test', 'high', 'test', '2025-08-28 10:00',
                           'Test Article', 'https://example.com', 
                           '2025-08-27 15:16', 'Test Source'])
            temp_path = Path(f.name)
        
        try:
            # 測試載入
            articles = Article.from_csv_file(temp_path, strict_validation=False)
            
            assert len(articles) == 1
            assert articles[0].id == 1
            assert articles[0].title == "Test Article"
            
        finally:
            temp_path.unlink()  # 清理臨時檔案
    
    def test_is_high_relevance(self):
        """測試高相關性判斷"""
        article = Article(
            id=1,
            title="Test",
            url="https://example.com",
            publish_time=datetime.now(),
            source="Test"
        )
        
        # 測試評分篩選
        article.relevance_score = 8.0
        assert article.is_high_relevance(threshold=7.0)
        
        article.relevance_score = 6.0
        assert not article.is_high_relevance(threshold=7.0)
        
        # 測試緊急度篩選
        article.relevance_score = 5.0
        article.urgency_level = "Breaking"
        assert article.is_high_relevance(threshold=7.0)


class TestProcessingBatch:
    """ProcessingBatch 測試"""
    
    def test_batch_creation(self):
        """測試批次創建"""
        articles = [
            Article(id=1, title="Test 1", url="https://example.com/1",
                   publish_time=datetime.now(), source="Source 1"),
            Article(id=2, title="Test 2", url="https://example.com/2", 
                   publish_time=datetime.now(), source="Source 2")
        ]
        
        batch = ProcessingBatch(
            id="batch_001",
            articles=articles,
            batch_size=2,
            processing_mode="balanced"
        )
        
        assert batch.id == "batch_001"
        assert len(batch.articles) == 2
        assert batch.status == "pending"
        
        titles = batch.get_titles_for_analysis()
        assert "Test 1" in titles
        assert "Test 2" in titles
    
    def test_batch_update_results(self):
        """測試批次結果更新"""
        articles = [
            Article(id=1, title="Test 1", url="https://example.com/1",
                   publish_time=datetime.now(), source="Source 1")
        ]
        
        batch = ProcessingBatch(
            id="batch_001", 
            articles=articles,
            batch_size=1,
            processing_mode="balanced"
        )
        
        results = [{
            'relevance_score': 8.5,
            'project_name': 'TestProject',
            'confidence': 'high',
            'keywords': ['test', 'crypto'],
            'project_category': 'DeFi',
            'urgency_level': 'Launch'
        }]
        
        batch.update_analysis_results(results)
        
        article = batch.articles[0]
        assert article.relevance_score == 8.5
        assert article.project_name == 'TestProject'
        assert article.confidence == 'high'
        assert article.keywords == ['test', 'crypto']
        assert article.project_category == 'DeFi'
        assert article.urgency_level == 'Launch'
        assert article.processing_status == "completed"


if __name__ == "__main__":
    pytest.main([__file__])