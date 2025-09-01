"""
Tests for Step 2 idempotency functionality.

Tests that Step 2 can reuse existing content when appropriate.
"""

import pytest
import tempfile
import os
import json
from pathlib import Path
from src.phase6.writers.step_writers import write_step2
from src.phase6.utils.timezone import now_utc_iso


@pytest.mark.e2e
class TestStep2Idempotency:
    """Test Step 2 idempotency functionality."""
    
    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.output_root = Path(self.temp_dir) / "output"
        self.content_root = Path(self.temp_dir) / "content"
        
        # Set environment for testing
        self.original_env = os.environ.copy()
        os.environ["OUTPUT_ROOT"] = str(self.output_root)
        os.environ["CONTENT_ROOT"] = str(self.content_root)
        os.environ["CRAWL_MODE"] = "stub"  # Use stub mode for testing
        os.environ["FORCE_RECRAWL"] = "0"  # Enable idempotency by default
        
        # Create test items
        self.test_items = [
            {
                "id": 1,
                "title": "Test Article 1",
                "url": "https://example.com/test1",
                "publish_time": "2024-01-01T10:00:00Z",
                "source": "test",
                "relevance_score": 7.0,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": "Test Project 1"
            },
            {
                "id": 2,
                "title": "Test Article 2", 
                "url": "https://example.com/test2",
                "publish_time": "2024-01-01T11:00:00Z",
                "source": "test",
                "relevance_score": 8.0,
                "urgency": "high",
                "confidence": "high",
                "project_name": "Test Project 2"
            }
        ]
    
    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        os.environ.clear()
        os.environ.update(self.original_env)
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_existing_content(self, checksum: str, content: str = "test content"):
        """Helper to create existing content file."""
        content_path = self.content_root / checksum[:2] / f"{checksum}.txt.gz"
        content_path.parent.mkdir(parents=True, exist_ok=True)
        
        import gzip
        with gzip.open(content_path, 'wt', encoding='utf-8') as f:
            f.write(content)
        
        return str(content_path)
    
    def test_first_run_no_reuse(self):
        """Test first run with no existing content (baseline)."""
        run_dir = self.output_root / "test_run_1"
        run_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=run_dir,
            run_id="test_run_1",
            paramhash6="abc123",
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Verify output exists
        assert jsonl_path.exists()
        assert meta_path.exists()
        
        # Load metadata
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        # Should have no reused records on first run
        idempotency_stats = meta_data.get("idempotency_stats", {})
        assert idempotency_stats.get("reused_records", 0) == 0
        assert idempotency_stats.get("new_fetches", 0) == len(self.test_items)
        assert idempotency_stats.get("force_recrawl", True) is False
        assert idempotency_stats.get("reuse_rate", 0.0) == 0.0
    
    def test_second_run_with_reuse(self):
        """Test second run reuses existing content."""
        # First run
        run_dir_1 = self.output_root / "test_run_1"
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="test_run_1",
            paramhash6="abc123",
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Load first run records and create actual content files
        records_1 = []
        with jsonl_path_1.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    records_1.append(record)
                    
                    # Create content file for successful records
                    if record.get("crawl_success") and record.get("checksum_sha256"):
                        checksum = record["checksum_sha256"]
                        if checksum and checksum != "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855":
                            self.create_existing_content(checksum, f"Content for article {record['id']}")
        
        # Second run with same parameters
        run_dir_2 = self.output_root / "test_run_2"
        run_dir_2.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_2, meta_path_2 = write_step2(
            out_dir=run_dir_2,
            run_id="test_run_2",
            paramhash6="abc123",  # Same paramhash
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=self.test_items,  # Same items
            dry_run=False
        )
        
        # Load second run metadata
        with meta_path_2.open('r', encoding='utf-8') as f:
            meta_data_2 = json.load(f)
        
        # Should have reused some records
        idempotency_stats = meta_data_2.get("idempotency_stats", {})
        reused_count = idempotency_stats.get("reused_records", 0)
        new_fetches = idempotency_stats.get("new_fetches", 0)
        
        # In stub mode, should reuse records with valid content
        assert reused_count > 0, "Expected some records to be reused"
        assert reused_count + new_fetches == len(self.test_items)
        assert idempotency_stats.get("reuse_rate", 0.0) > 0
        
        # Check that reused records have correct metadata
        records_2 = []
        with jsonl_path_2.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    records_2.append(record)
                    
                    if record.get("crawl_method") == "reused":
                        # Verify idempotency metadata
                        assert "idempotency" in record.get("extraction_metadata", {})
                        idempotency_info = record["extraction_metadata"]["idempotency"]
                        assert "reused_from_run_id" in idempotency_info
                        assert "original_crawl_timestamp" in idempotency_info
    
    def test_force_recrawl_disables_reuse(self):
        """Test that FORCE_RECRAWL=1 disables reuse."""
        # First run
        run_dir_1 = self.output_root / "test_run_force_1" 
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="test_run_force_1",
            paramhash6="force123",
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Create content files from first run
        with jsonl_path_1.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    if record.get("crawl_success") and record.get("checksum_sha256"):
                        checksum = record["checksum_sha256"]
                        if checksum and checksum != "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855":
                            self.create_existing_content(checksum)
        
        # Second run with FORCE_RECRAWL=1
        os.environ["FORCE_RECRAWL"] = "1"
        
        run_dir_2 = self.output_root / "test_run_force_2"
        run_dir_2.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_2, meta_path_2 = write_step2(
            out_dir=run_dir_2,
            run_id="test_run_force_2",
            paramhash6="force123",  # Same paramhash
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Load metadata
        with meta_path_2.open('r', encoding='utf-8') as f:
            meta_data_2 = json.load(f)
        
        # Should not reuse any records due to FORCE_RECRAWL
        idempotency_stats = meta_data_2.get("idempotency_stats", {})
        assert idempotency_stats.get("reused_records", 0) == 0
        assert idempotency_stats.get("new_fetches", 0) == len(self.test_items)
        assert idempotency_stats.get("force_recrawl", False) is True
        assert idempotency_stats.get("reuse_rate", 0.0) == 0.0
    
    def test_missing_content_file_no_reuse(self):
        """Test that records with missing content files are not reused."""
        # Create a fake existing Step 2 file with non-existent content paths
        run_dir_fake = self.output_root / "fake_run"
        run_dir_fake.mkdir(parents=True, exist_ok=True)
        
        fake_jsonl = run_dir_fake / "step2_fake_abc123_v1.0.0.jsonl"
        fake_record = {
            "id": 1,
            "title": "Fake Article",
            "url": "https://example.com/fake",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "fake",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Fake Project",
            "content_path": "data/content/nonexistent/fake.txt.gz",  # File doesn't exist
            "text_length": 1000,
            "checksum_sha256": "fake1234567890abcdef",
            "crawl_method": "live",
            "crawl_success": True,
            "crawl_timestamp": "2024-01-01T10:05:00Z",
            "extraction_metadata": {}
        }
        
        with fake_jsonl.open('w', encoding='utf-8') as f:
            f.write(json.dumps(fake_record, ensure_ascii=False) + "\n")
        
        # Now run with same ID but different URL to test that missing content prevents reuse
        test_items_modified = [{
            **self.test_items[0],
            "id": 1,  # Same ID as fake record
            "url": "https://example.com/real"  # Different URL
        }]
        
        run_dir_real = self.output_root / "real_run"
        run_dir_real.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=run_dir_real,
            run_id="real_run",
            paramhash6="abc123",  # Same paramhash as fake
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=test_items_modified,
            dry_run=False
        )
        
        # Should not reuse the fake record due to missing content file
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        idempotency_stats = meta_data.get("idempotency_stats", {})
        assert idempotency_stats.get("reused_records", 0) == 0
        assert idempotency_stats.get("new_fetches", 0) == 1
    
    def test_empty_checksum_no_reuse(self):
        """Test that records with empty checksums are not reused."""
        # Create fake existing record with empty checksum
        run_dir_fake = self.output_root / "empty_checksum_run"
        run_dir_fake.mkdir(parents=True, exist_ok=True)
        
        fake_jsonl = run_dir_fake / "step2_fake_empty123_v1.0.0.jsonl"
        empty_checksum = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        
        fake_record = {
            **self.test_items[0],
            "content_path": "data/content/empty/empty.txt.gz",
            "text_length": 0,
            "checksum_sha256": empty_checksum,  # Empty content checksum
            "crawl_method": "live",
            "crawl_success": False,
            "crawl_timestamp": "2024-01-01T10:05:00Z",
            "extraction_metadata": {}
        }
        
        with fake_jsonl.open('w', encoding='utf-8') as f:
            f.write(json.dumps(fake_record, ensure_ascii=False) + "\n")
        
        # Run with same item
        run_dir_real = self.output_root / "real_empty_run"
        run_dir_real.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=run_dir_real,
            run_id="real_empty_run",
            paramhash6="empty123",  # Same paramhash
            schema_version="1.0.0",
            input_file="test_input.csv",
            items_step1=[self.test_items[0]],
            dry_run=False
        )
        
        # Should not reuse record with empty checksum
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        idempotency_stats = meta_data.get("idempotency_stats", {})
        assert idempotency_stats.get("reused_records", 0) == 0
        assert idempotency_stats.get("new_fetches", 0) == 1
