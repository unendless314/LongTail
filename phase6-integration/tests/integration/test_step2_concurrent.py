"""
Tests for Step 2 concurrent processing functionality.

Tests concurrent crawling and extraction with ThreadPoolExecutor.
"""
import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch
import sys
import os

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.writers.step_writers import write_step2, process_single_article
from src.phase6.core.crawler import create_fetcher
from src.phase6.core.extract import create_extractor


class TestStep2Concurrent:
    """Test Step 2 concurrent processing."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_content_root = os.getenv("CONTENT_ROOT")
        os.environ["CONTENT_ROOT"] = str(self.temp_dir / "content")
        os.environ["CRAWL_MODE"] = "stub"
        os.environ["RESPECT_ROBOTS_TXT"] = "0"
    
    def teardown_method(self):
        """Cleanup test environment."""
        if self.original_content_root:
            os.environ["CONTENT_ROOT"] = self.original_content_root
        elif "CONTENT_ROOT" in os.environ:
            del os.environ["CONTENT_ROOT"]
    
    def create_test_items(self, count: int):
        """Create test items for concurrent processing."""
        return [
            {
                "id": i,
                "title": f"Concurrent Test Article {i}",
                "url": f"https://example.com/article/{i}",
                "publish_time": "2025-09-01T10:00:00Z",
                "source": "example.com",
                "relevance_score": 8.0,
                "urgency": "normal",
                "confidence": "high",
                "project_name": f"ConcurrentCoin{i}"
            }
            for i in range(1, count + 1)
        ]
    
    def test_process_single_article(self):
        """Test single article processing function."""
        item = {
            "id": 1,
            "title": "Single Test Article",
            "url": "https://example.com/test",
            "publish_time": "2025-09-01T10:00:00Z",
            "source": "example.com",
            "relevance_score": 8.0,
            "urgency": "high",
            "confidence": "medium",
            "project_name": "TestCoin"
        }
        
        fetcher = create_fetcher()
        extractor = create_extractor()
        generated_at = "2025-09-01T11:00:00Z"
        
        result = process_single_article(item, fetcher, extractor, generated_at)
        
        assert result.id == 1
        assert result.title == "Single Test Article"
        assert result.crawl_success is True
        assert result.text_length > 0
        assert result.crawl_timestamp == generated_at
        assert result.extraction_metadata["status_code"] == 200
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "1"})
    def test_sequential_processing(self):
        """Test sequential processing when concurrency is disabled."""
        items = self.create_test_items(3)
        
        jsonl_path, meta_path = write_step2(
            self.temp_dir, "test-run", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        # Verify files exist
        assert jsonl_path.exists()
        assert meta_path.exists()
        
        # Check metadata
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        
        stats = meta["processing_stats"]
        assert stats["total_processed"] == 3
        assert stats["concurrent_workers"] == 1
        assert stats["processing_mode"] == "sequential"
        
        # Check JSONL content
        lines = jsonl_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 3
        
        records = [json.loads(line) for line in lines]
        # Should be sorted by ID
        assert records[0]["id"] == 1
        assert records[1]["id"] == 2
        assert records[2]["id"] == 3
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "3"})
    def test_concurrent_processing(self):
        """Test concurrent processing with multiple workers."""
        items = self.create_test_items(5)
        
        jsonl_path, meta_path = write_step2(
            self.temp_dir, "test-run", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        # Check metadata
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        
        stats = meta["processing_stats"]
        assert stats["total_processed"] == 5
        assert stats["concurrent_workers"] == 3
        assert stats["processing_mode"] == "concurrent"
        assert stats["articles_per_second"] > 0
        
        # Check JSONL content
        lines = jsonl_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 5
        
        records = [json.loads(line) for line in lines]
        # Should be sorted by ID regardless of processing order
        assert records[0]["id"] == 1
        assert records[1]["id"] == 2
        assert records[2]["id"] == 3
        assert records[3]["id"] == 4
        assert records[4]["id"] == 5
        
        # All should be successful with stub fetcher
        for record in records:
            assert record["crawl_success"] is True
            assert record["text_length"] > 0
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "2"})
    def test_concurrent_error_handling(self):
        """Test concurrent processing handles errors gracefully."""
        items = self.create_test_items(3)
        # Add an item with bad URL to test error handling
        items.append({
            "id": 999,
            "title": "Bad URL Article",
            "url": "not-a-valid-url",
            "publish_time": "2025-09-01T10:00:00Z",
            "source": "error.com",
            "relevance_score": 8.0,
            "urgency": "normal",
            "confidence": "low",
            "project_name": None
        })
        
        jsonl_path, meta_path = write_step2(
            self.temp_dir, "test-run", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        # Check all records were processed
        lines = jsonl_path.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 4
        
        records = [json.loads(line) for line in lines]
        
        # Find the bad URL record
        bad_record = next(r for r in records if r["id"] == 999)
        # Should handle gracefully (stub fetcher might still succeed)
        assert "crawl_success" in bad_record
        assert "extraction_metadata" in bad_record
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "10"})
    def test_concurrent_performance(self):
        """Test concurrent processing performance with larger batch."""
        items = self.create_test_items(20)
        
        import time
        start_time = time.time()
        
        jsonl_path, meta_path = write_step2(
            self.temp_dir, "test-run", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        duration = time.time() - start_time
        
        # Check metadata performance stats
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        
        stats = meta["processing_stats"]
        assert stats["total_processed"] == 20
        assert stats["processing_mode"] == "concurrent"
        assert stats["articles_per_second"] > 5  # Should be reasonably fast
        
        # Processing should complete within reasonable time
        assert duration < 10  # Should complete within 10 seconds
        
        print(f"Processed {stats['total_processed']} articles in {stats['processing_duration_seconds']}s")
        print(f"Rate: {stats['articles_per_second']} articles/sec with {stats['concurrent_workers']} workers")
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "5"})
    def test_concurrent_content_consistency(self):
        """Test that concurrent processing produces consistent content."""
        items = self.create_test_items(8)
        
        # Run twice to ensure consistency
        jsonl_path1, _ = write_step2(
            self.temp_dir / "run1", "test-run-1", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        jsonl_path2, _ = write_step2(
            self.temp_dir / "run2", "test-run-2", "abc123", "1.0.0", 
            "test_input.json", items, dry_run=False
        )
        
        # Read both results
        records1 = [json.loads(line) for line in jsonl_path1.read_text().strip().split("\n")]
        records2 = [json.loads(line) for line in jsonl_path2.read_text().strip().split("\n")]
        
        assert len(records1) == len(records2) == 8
        
        # Compare records (excluding timestamps which will differ)
        for r1, r2 in zip(records1, records2):
            assert r1["id"] == r2["id"]
            assert r1["title"] == r2["title"]
            assert r1["url"] == r2["url"]
            # Content should be deterministic for same URLs
            assert r1["checksum_sha256"] == r2["checksum_sha256"]
            assert r1["text_length"] == r2["text_length"]
    
    @patch.dict(os.environ, {"CONCURRENT_REQUESTS": "2"})
    def test_concurrent_with_single_item(self):
        """Test concurrent processing gracefully handles single item (falls back to sequential)."""
        items = self.create_test_items(1)
        
        jsonl_path, meta_path = write_step2(
            self.temp_dir, "test-run", "abc123", "1.0.0",
            "test_input.json", items, dry_run=False
        )
        
        # Check metadata - should fall back to sequential for single item
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        
        stats = meta["processing_stats"]
        assert stats["total_processed"] == 1
        # Single item should use sequential mode regardless of CONCURRENT_REQUESTS
        assert stats["processing_mode"] == "sequential"
        assert stats["concurrent_workers"] == 1
