"""
Unit tests for src.phase6.writers.step_writers module.

Tests file naming, JSON/JSONL parsing, placeholder files, and field completeness.
"""
import pytest
import json
import tempfile
import gzip
import os
from pathlib import Path
from unittest.mock import patch
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.writers.step_writers import (
    write_step1, write_step2, write_step3, 
    ensure_empty_placeholder, EMPTY_SHA256, get_empty_content_path
)


class TestWriteStep1:
    """Test Step 1 JSON output writing."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        # Set content root to temp directory for isolation
        self.original_content_root = os.getenv("CONTENT_ROOT")
        os.environ["CONTENT_ROOT"] = str(self.temp_dir / "content")
    
    def teardown_method(self):
        """Cleanup test environment."""
        if self.original_content_root:
            os.environ["CONTENT_ROOT"] = self.original_content_root
        elif "CONTENT_ROOT" in os.environ:
            del os.environ["CONTENT_ROOT"]
    
    def setup_test_data(self):
        """Setup test data for Step 1 tests."""
        self.run_id = "20250901-abc123"
        self.paramhash6 = "abc123"
        self.schema_version = "1.0.0"
        self.generated_at = "2025-09-01T10:00:00+00:00"
        self.input_file = "test_input.csv"
        self.params = {"threshold": 7.0, "dry_run": True}
        self.items = [
            {
                "id": 1,
                "title": "Test Article",
                "url": "https://example.com/test",
                "publish_time": "2025-09-01T09:00:00+00:00",
                "source": "example.com",
                "relevance_score": 7.5,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": None
            }
        ]
    
    def test_step1_filename_format(self):
        """Test Step 1 output filename follows correct format."""
        self.setup_test_data()
        output_path = write_step1(
            self.temp_dir, self.run_id, self.paramhash6, 
            self.schema_version, self.generated_at, self.input_file,
            self.params, self.items
        )
        
        expected_name = f"step1_20250901T100000Z_{self.paramhash6}_v{self.schema_version}.json"
        assert output_path.name == expected_name
        assert output_path.exists()
    
    def test_step1_json_structure(self):
        """Test Step 1 JSON output structure and content."""
        self.setup_test_data()
        output_path = write_step1(
            self.temp_dir, self.run_id, self.paramhash6,
            self.schema_version, self.generated_at, self.input_file,
            self.params, self.items
        )
        
        with output_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Check metadata structure
        assert "metadata" in data
        metadata = data["metadata"]
        assert metadata["schema_version"] == self.schema_version
        assert metadata["producer"] == "phase6:title_filter_task"
        assert metadata["generated_at"] == self.generated_at
        assert metadata["run_id"] == self.run_id
        assert metadata["input_file"] == self.input_file
        assert metadata["params"] == self.params
        
        # Check articles structure
        assert "relevant_articles" in data
        assert len(data["relevant_articles"]) == 1
        article = data["relevant_articles"][0]
        assert article["id"] == 1
        assert article["title"] == "Test Article"
        assert article["url"] == "https://example.com/test"


class TestWriteStep2:
    """Test Step 2 JSONL and meta.json output writing."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.run_id = "20250901-abc123"
        self.paramhash6 = "abc123"
        self.schema_version = "1.0.0"
        self.input_file = "test_input.csv"
        self.items_step1 = [
            {
                "id": 1,
                "title": "Test Article",
                "url": "https://example.com/test",
                "publish_time": "2025-09-01T09:00:00+00:00",
                "source": "example.com",
                "relevance_score": 7.5,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": None
            }
        ]
    
    def test_step2_filename_format(self):
        """Test Step 2 output filenames follow correct format."""
        with patch('src.phase6.writers.step_writers.now_utc_iso') as mock_now:
            mock_now.return_value = "2025-09-01T11:00:00+00:00"
            
            jsonl_path, meta_path = write_step2(
                self.temp_dir, self.run_id, self.paramhash6,
                self.schema_version, self.input_file, self.items_step1,
                dry_run=True  # Use dry-run for testing
            )
        
        expected_jsonl = f"step2_20250901T110000Z_{self.paramhash6}_v{self.schema_version}.jsonl"
        expected_meta = f"step2_20250901T110000Z_{self.paramhash6}_v{self.schema_version}.meta.json"
        
        assert jsonl_path.name == expected_jsonl
        assert meta_path.name == expected_meta
        assert jsonl_path.exists()
        assert meta_path.exists()
    
    def test_step2_jsonl_content(self):
        """Test Step 2 JSONL content structure."""
        with patch('src.phase6.writers.step_writers.now_utc_iso') as mock_now:
            mock_now.return_value = "2025-09-01T11:00:00+00:00"
            
            jsonl_path, _ = write_step2(
                self.temp_dir, self.run_id, self.paramhash6,
                self.schema_version, self.input_file, self.items_step1,
                dry_run=True  # Use dry-run for testing
            )
        
        # Read and parse JSONL
        lines = jsonl_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 1
        
        record = json.loads(lines[0])
        
        # Check required fields from Step 1 are preserved
        assert record["id"] == 1
        assert record["title"] == "Test Article"
        assert record["url"] == "https://example.com/test"
        assert record["publish_time"] == "2025-09-01T09:00:00+00:00"
        assert record["source"] == "example.com"
        assert record["relevance_score"] == 7.5
        assert record["urgency"] == "normal"
        assert record["confidence"] == "medium"
        assert record["project_name"] is None
        
        # Check Step 2 specific fields
        assert record["content_path"] == get_empty_content_path()
        assert record["text_length"] == 0
        assert record["checksum_sha256"] == EMPTY_SHA256
        assert record["crawl_method"] == "dryrun"
        assert record["crawl_success"] is False
        assert record["crawl_timestamp"] == "2025-09-01T11:00:00+00:00"
        
        # Check extraction metadata
        extraction = record["extraction_metadata"]
        assert extraction["final_url"] == "https://example.com/test"
        assert extraction["status_code"] == 0
        assert extraction["robots_allowed"] is False
    
    def test_step2_meta_json(self):
        """Test Step 2 meta.json structure."""
        with patch('src.phase6.writers.step_writers.now_utc_iso') as mock_now:
            mock_now.return_value = "2025-09-01T11:00:00+00:00"
            
            _, meta_path = write_step2(
                self.temp_dir, self.run_id, self.paramhash6,
                self.schema_version, self.input_file, self.items_step1,
                dry_run=True  # Use dry-run for testing
            )
        
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        
        # Check metadata structure
        assert "metadata" in meta
        metadata = meta["metadata"]
        assert metadata["schema_version"] == self.schema_version
        assert metadata["producer"] == "phase6:content_crawl_task"
        assert metadata["generated_at"] == "2025-09-01T11:00:00+00:00"
        assert metadata["run_id"] == self.run_id
        assert metadata["input_file"] == self.input_file
        
        # Check params structure
        params = metadata["params"]
        assert params["crawl_strategy"] == "dryrun"
        assert "max_concurrent" in params
        assert "respect_robots" in params
    
    def test_empty_placeholder_creation(self):
        """Test empty content placeholder file creation."""
        # Clean up any existing placeholder
        placeholder_path = Path(get_empty_content_path())
        if placeholder_path.exists():
            placeholder_path.unlink()
            
        ensure_empty_placeholder()
        
        assert placeholder_path.exists()
        
        # Verify it's a valid gzip file with empty content
        with gzip.open(placeholder_path, "rb") as gz:
            content = gz.read()
            assert content == b""


class TestWriteStep3:
    """Test Step 3 projects JSON output writing."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.run_id = "20250901-abc123"
        self.paramhash6 = "abc123"
        self.schema_version = "1.0.0"
        self.input_file = "test_input.csv"
    
    def test_step3_filename_format(self):
        """Test Step 3 output filename follows correct format."""
        with patch('src.phase6.writers.step_writers.now_utc_iso') as mock_now:
            mock_now.return_value = "2025-09-01T12:00:00+00:00"
            
            output_path = write_step3(
                self.temp_dir, self.run_id, self.paramhash6,
                self.schema_version, self.input_file
            )
        
        expected_name = f"projects_20250901T120000Z_{self.paramhash6}_v{self.schema_version}.json"
        assert output_path.name == expected_name
        assert output_path.exists()
    
    def test_step3_json_structure(self):
        """Test Step 3 JSON output structure."""
        with patch('src.phase6.writers.step_writers.now_utc_iso') as mock_now:
            mock_now.return_value = "2025-09-01T12:00:00+00:00"
            
            output_path = write_step3(
                self.temp_dir, self.run_id, self.paramhash6,
                self.schema_version, self.input_file
            )
        
        with output_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Check metadata structure
        assert "metadata" in data
        metadata = data["metadata"]
        assert metadata["schema_version"] == self.schema_version
        assert metadata["producer"] == "phase6:project_analysis_task"
        assert metadata["generated_at"] == "2025-09-01T12:00:00+00:00"
        assert metadata["run_id"] == self.run_id
        assert metadata["input_file"] == self.input_file
        
        # Check params structure
        params = metadata["params"]
        assert params["processing_mode"] == "balanced"  # Default from env
        assert params["analysis_batch_size"] == 1
        assert params["enable_batching"] is False
        
        # Check projects structure (empty for dry-run)
        assert "projects" in data
        assert data["projects"] == []


class TestStepWritersIntegration:
    """Test integration scenarios for step writers."""
    
    def test_directory_creation(self):
        """Test that output directories are created when they don't exist."""
        temp_dir = Path(tempfile.mkdtemp())
        non_existent_dir = temp_dir / "nonexistent" / "nested"
        
        # Should not fail even if directory doesn't exist
        output_path = write_step1(
            non_existent_dir, "test-run", "abc123", "1.0.0",
            "2025-09-01T10:00:00+00:00", "test.csv", {}, []
        )
        
        assert output_path.exists()
        assert output_path.parent == non_existent_dir
    
    def test_unicode_handling(self):
        """Test proper Unicode handling in output files."""
        temp_dir = Path(tempfile.mkdtemp())
        items = [{
            "id": 1,
            "title": "測試文章標題 🚀",
            "url": "https://測試.com/文章",
            "publish_time": "2025-09-01T09:00:00+00:00",
            "source": "測試來源",
            "relevance_score": 7.5,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "測試項目"
        }]
        
        output_path = write_step1(
            temp_dir, "test-run", "abc123", "1.0.0",
            "2025-09-01T10:00:00+00:00", "test.csv", {}, items
        )
        
        # Read back and verify Unicode is preserved
        with output_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        
        article = data["relevant_articles"][0]
        assert article["title"] == "測試文章標題 🚀"
        assert article["source"] == "測試來源"
        assert article["project_name"] == "測試項目"
