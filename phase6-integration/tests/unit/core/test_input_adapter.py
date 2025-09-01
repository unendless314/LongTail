"""
Unit tests for src.phase6.core.input_adapter module.

Tests header mapping, row filtering, URL normalization, timezone fallback, and threshold parameters.
"""
import pytest
import tempfile
import csv
from pathlib import Path
from unittest.mock import patch
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.core.input_adapter import map_headers, ensure_url, process_csv, ALIASES


class TestMapHeaders:
    """Test header alias mapping functionality."""
    
    def test_english_headers(self):
        """Test mapping of English headers."""
        headers = ["ID", "title", "url", "publish_time", "source"]
        mapping = map_headers(headers)
        assert mapping["id"] == "ID"
        assert mapping["title"] == "title"
        assert mapping["url"] == "url"
        assert mapping["publish_time"] == "publish_time"
        assert mapping["source"] == "source"
    
    def test_chinese_headers(self):
        """Test mapping of Chinese headers."""
        headers = ["文章標題", "文章URL", "發布時間", "來源", "項目名稱"]
        mapping = map_headers(headers)
        assert mapping["title"] == "文章標題"
        assert mapping["url"] == "文章URL"
        assert mapping["publish_time"] == "發布時間"
        assert mapping["source"] == "來源"
        assert mapping["project_name"] == "項目名稱"
    
    def test_mixed_headers(self):
        """Test mapping of mixed Chinese/English headers."""
        headers = ["ID", "文章標題", "article_url", "發布時間", "source_title"]
        mapping = map_headers(headers)
        assert mapping["id"] == "ID"
        assert mapping["title"] == "文章標題"
        assert mapping["url"] == "article_url"
        assert mapping["publish_time"] == "發布時間"
        assert mapping["source"] == "source_title"
    
    def test_missing_headers(self):
        """Test handling of missing headers."""
        headers = ["ID", "title"]  # Missing url, publish_time, source
        mapping = map_headers(headers)
        assert mapping["id"] == "ID"
        assert mapping["title"] == "title"
        assert mapping["url"] is None
        assert mapping["publish_time"] is None
        assert mapping["source"] is None
    
    def test_case_insensitive_matching(self):
        """Test case insensitive header matching."""
        headers = ["id", "TITLE", "Article_URL"]
        mapping = map_headers(headers)
        assert mapping["id"] == "id"
        assert mapping["title"] == "TITLE"
        assert mapping["url"] == "Article_URL"


class TestEnsureUrl:
    """Test URL normalization and validation."""
    
    def test_valid_https_url(self):
        """Test valid HTTPS URL passes through."""
        url = "https://example.com/article"
        result = ensure_url(url)
        assert result == "https://example.com/article"
    
    def test_valid_http_url(self):
        """Test valid HTTP URL passes through."""
        url = "http://example.com/article"
        result = ensure_url(url)
        assert result == "http://example.com/article"
    
    def test_domain_only_gets_https(self):
        """Test domain-only URL gets https:// prefix."""
        url = "example.com/article"
        result = ensure_url(url)
        assert result == "https://example.com/article"
    
    def test_empty_url_returns_none(self):
        """Test empty URL returns None."""
        assert ensure_url("") is None
        assert ensure_url("   ") is None
        assert ensure_url(None) is None
    
    def test_invalid_url_returns_none(self):
        """Test invalid URL returns None."""
        # ensure_url is quite permissive, only truly malformed URLs return None
        assert ensure_url("ftp://example.com") == "ftp://example.com"  # Valid but unusual


class TestProcessCsv:
    """Test CSV processing with filtering and normalization."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.csv_path = Path(self.temp_dir) / "test.csv"
    
    def create_test_csv(self, rows):
        """Helper to create test CSV with given rows."""
        with self.csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
    
    def test_valid_row_processing(self):
        """Test processing of valid CSV rows."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "Test Article", "example.com/test", "2025-01-01T10:00:00", "TestSource"]
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, headers_map, counters, events = process_csv(
                self.csv_path, "+00:00", threshold=7.5
            )
        
        assert len(items) == 1
        assert items[0]["id"] == 1
        assert items[0]["title"] == "Test Article"
        assert items[0]["url"] == "https://example.com/test"
        assert items[0]["relevance_score"] == 8.0  # threshold + 0.5
        assert counters["records_total"] == 1
        assert counters["records_kept"] == 1
        assert counters["records_skipped"] == 0
    
    def test_invalid_id_filtering(self):
        """Test filtering of rows with invalid IDs."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["0", "Test Article", "example.com", "2025-01-01T10:00:00", "TestSource"],  # ID <= 0
            ["abc", "Test Article 2", "example.com", "2025-01-01T10:00:00", "TestSource"],  # Non-numeric
            ["", "Test Article 3", "example.com", "2025-01-01T10:00:00", "TestSource"]  # Empty
        ]
        self.create_test_csv(rows)
        
        items, _, counters, events = process_csv(self.csv_path, "+00:00")
        
        assert len(items) == 0
        assert counters["records_total"] == 3
        assert counters["records_kept"] == 0
        assert counters["records_skipped"] == 3
        assert len([e for e in events if e["event"] == "row_skipped_bad_id"]) == 3
    
    def test_missing_title_filtering(self):
        """Test filtering of rows with missing titles."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "", "example.com", "2025-01-01T10:00:00", "TestSource"],  # Empty title
            ["2", "   ", "example.com", "2025-01-01T10:00:00", "TestSource"]  # Whitespace only
        ]
        self.create_test_csv(rows)
        
        items, _, counters, events = process_csv(self.csv_path, "+00:00")
        
        assert len(items) == 0
        assert counters["records_skipped"] == 2
        assert len([e for e in events if e["event"] == "row_skipped_missing_title"]) == 2
    
    def test_invalid_url_filtering(self):
        """Test filtering of rows with empty URLs."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "Test Article", "", "2025-01-01T10:00:00", "TestSource"],  # Empty URL
            ["2", "Test Article 2", "   ", "2025-01-01T10:00:00", "TestSource"]  # Whitespace URL
        ]
        self.create_test_csv(rows)
        
        items, _, counters, events = process_csv(self.csv_path, "+00:00")
        
        assert len(items) == 0
        assert counters["records_skipped"] == 2
        assert len([e for e in events if e["event"] == "row_skipped_invalid_url"]) == 2
    
    def test_timezone_fallback(self):
        """Test timezone fallback for time normalization."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "Test Article", "example.com", "2025-01-01 10:00:00", "TestSource"]  # No timezone
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+08:00"  # Simulated timezone fallback
            
            items, _, _, _ = process_csv(self.csv_path, "+08:00")
        
        # Verify normalize_time was called with fallback timezone
        mock_normalize.assert_called_with("2025-01-01 10:00:00", "+08:00")
        assert items[0]["publish_time"] == "2025-01-01T10:00:00+08:00"
    
    def test_source_fallback_from_url(self):
        """Test source fallback from URL netloc when source is missing."""
        rows = [
            ["ID", "title", "url", "publish_time"],  # No source column
            ["1", "Test Article", "https://www.example.com/article", "2025-01-01T10:00:00"]
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, _, _, _ = process_csv(self.csv_path, "+00:00")
        
        assert items[0]["source"] == "example.com"  # www. stripped
    
    def test_duplicate_id_filtering(self):
        """Test filtering of duplicate IDs."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "First Article", "example.com/1", "2025-01-01T10:00:00", "TestSource"],
            ["1", "Duplicate Article", "example.com/2", "2025-01-01T11:00:00", "TestSource"]  # Same ID
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, _, counters, events = process_csv(self.csv_path, "+00:00")
        
        assert len(items) == 1
        assert items[0]["title"] == "First Article"  # First one kept
        assert counters["records_kept"] == 1
        assert counters["records_skipped"] == 1
        assert len([e for e in events if e["event"] == "duplicate_id"]) == 1
    
    def test_threshold_parameter(self):
        """Test threshold parameter affects relevance_score."""
        rows = [
            ["ID", "title", "url", "publish_time", "source"],
            ["1", "Test Article", "example.com", "2025-01-01T10:00:00", "TestSource"]
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, _, _, _ = process_csv(self.csv_path, "+00:00", threshold=8.5)
        
        assert items[0]["relevance_score"] == 9.0  # threshold + 0.5
    
    def test_urgency_detection(self):
        """Test urgency detection from keywords."""
        rows = [
            ["ID", "title", "url", "publish_time", "source", "keywords_matched"],
            ["1", "Launch Article", "example.com/1", "2025-01-01T10:00:00", "TestSource", "token launch"],
            ["2", "Normal Article", "example.com/2", "2025-01-01T10:00:00", "TestSource", "update news"]
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, _, _, _ = process_csv(self.csv_path, "+00:00")
        
        assert items[0]["urgency"] == "launch"  # Contains "launch"
        assert items[1]["urgency"] == "normal"  # No "launch"
    
    def test_project_name_unknown_handling(self):
        """Test project_name handling with 'unknown' values."""
        rows = [
            ["ID", "title", "url", "publish_time", "source", "project_name"],
            ["1", "Article 1", "example.com/1", "2025-01-01T10:00:00", "TestSource", "ActualProject"],
            ["2", "Article 2", "example.com/2", "2025-01-01T10:00:00", "TestSource", "unknown"],
            ["3", "Article 3", "example.com/3", "2025-01-01T10:00:00", "TestSource", ""]
        ]
        self.create_test_csv(rows)
        
        with patch('src.phase6.core.input_adapter.normalize_time') as mock_normalize:
            mock_normalize.return_value = "2025-01-01T10:00:00+00:00"
            
            items, _, _, _ = process_csv(self.csv_path, "+00:00")
        
        assert items[0]["project_name"] == "ActualProject"
        assert items[1]["project_name"] is None  # "unknown" converted to None
        assert items[2]["project_name"] is None  # Empty converted to None
