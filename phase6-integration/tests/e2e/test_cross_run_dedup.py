"""
End-to-end tests for cross-run deduplication functionality.

Tests the complete cross-run index integration with Step 2 pipeline.
"""

import pytest
import tempfile
import os
import json
import gzip
from pathlib import Path
from src.phase6.writers.step_writers import write_step2
from src.phase6.utils.timezone import now_utc_iso


@pytest.mark.e2e
class TestCrossRunDedup:
    """Test cross-run deduplication E2E functionality."""
    
    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.output_root = Path(self.temp_dir) / "output"
        self.content_root = Path(self.temp_dir) / "content"
        
        # Set environment for testing
        self.original_env = os.environ.copy()
        os.environ["OUTPUT_ROOT"] = str(self.output_root)
        os.environ["CONTENT_ROOT"] = str(self.content_root)
        os.environ["CRAWL_MODE"] = "stub"
        os.environ["ENABLE_CROSS_RUN_INDEX"] = "1"
        os.environ["INDEX_MAX_AGE_DAYS"] = "14"
        os.environ["FORCE_RECRAWL"] = "0"
        os.environ["ENABLE_DEDUPLICATION"] = "1"
        
        # Test items
        self.test_items = [
            {
                "id": 1,
                "title": "Cross-Run Test Article 1",
                "url": "https://example.com/cross-run-test1",
                "publish_time": "2024-01-01T10:00:00Z",
                "source": "test_source",
                "relevance_score": 8.5,
                "urgency": "high",
                "confidence": "high",
                "project_name": "CrossRun Project 1"
            },
            {
                "id": 2,
                "title": "Cross-Run Test Article 2",
                "url": "https://example.com/cross-run-test2",
                "publish_time": "2024-01-01T11:00:00Z",
                "source": "test_source",
                "relevance_score": 7.0,
                "urgency": "medium",
                "confidence": "medium",
                "project_name": "CrossRun Project 2"
            },
            {
                "id": 3,
                "title": "Cross-Run Test Article 3",
                "url": "https://example.com/cross-run-test3",
                "publish_time": "2024-01-01T12:00:00Z",
                "source": "test_source",
                "relevance_score": 6.5,
                "urgency": "low",
                "confidence": "low",
                "project_name": "CrossRun Project 3"
            }
        ]
        
    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        os.environ.clear()
        os.environ.update(self.original_env)
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def get_content_files(self, jsonl_path: Path) -> dict:
        """Extract content files from Step 2 output."""
        content_files = {}
        
        with jsonl_path.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    content_path = Path(record.get("content_path", ""))
                    if content_path.exists():
                        content_files[record["id"]] = {
                            "path": str(content_path),
                            "checksum": record.get("checksum_sha256"),
                            "url": record.get("url")
                        }
        
        return content_files
    
    def test_e2e_cold_cache_first_run(self):
        """Test E2E: First run with cold cache (no reuse expected)."""
        run_dir_1 = self.output_root / "cold_cache_run"
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="cold_cache_run",
            paramhash6="cold123",
            schema_version="1.0.0",
            input_file="test_input_cold.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Verify files exist
        assert jsonl_path_1.exists()
        assert meta_path_1.exists()
        
        # Load and verify metadata
        with meta_path_1.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        # Should be cold cache (first run)
        cross_run_stats = meta_data.get("cross_run_index_stats", {})
        assert cross_run_stats.get("cache_state") == "cold"
        assert cross_run_stats.get("index_loaded_entries", 0) == 0
        assert cross_run_stats.get("index_reused_count", 0) == 0
        assert cross_run_stats.get("index_reuse_rate", 0.0) == 0.0
        
        # Should have processed all items as new fetches
        idempotency_stats = meta_data.get("idempotency_stats", {})
        assert idempotency_stats.get("new_fetches", 0) == len(self.test_items)
        assert idempotency_stats.get("reused_records", 0) == 0
        
        # Verify index delta file was created
        delta_file = run_dir_1 / "index.delta.jsonl"
        assert delta_file.exists()
        
        # Verify global index was created
        index_dir = self.output_root / "index"
        assert index_dir.exists()
        
        # Check for index files (monthly rotation)
        index_files = list(index_dir.glob("step2_url_index*.jsonl"))
        assert len(index_files) > 0
    
    def test_e2e_warm_cache_same_paramhash(self):
        """Test E2E: Second run with same paramhash should reuse content via index."""
        # First run
        run_dir_1 = self.output_root / "warm_run_1"
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="warm_run_1",
            paramhash6="warm123",
            schema_version="1.0.0",
            input_file="test_input_warm.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Get content files from first run
        content_files_1 = self.get_content_files(jsonl_path_1)
        assert len(content_files_1) > 0
        
        # Second run with same paramhash
        run_dir_2 = self.output_root / "warm_run_2"
        run_dir_2.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_2, meta_path_2 = write_step2(
            out_dir=run_dir_2,
            run_id="warm_run_2",
            paramhash6="warm123",  # Same paramhash
            schema_version="1.0.0",
            input_file="test_input_warm.csv",
            items_step1=self.test_items,  # Same items
            dry_run=False
        )
        
        # Load second run metadata
        with meta_path_2.open('r', encoding='utf-8') as f:
            meta_data_2 = json.load(f)
        
        # Should be warm cache now
        cross_run_stats = meta_data_2.get("cross_run_index_stats", {})
        assert cross_run_stats.get("cache_state") == "warm"
        assert cross_run_stats.get("index_loaded_entries", 0) > 0
        
        # Should have significant reuse (either from index or file scan)
        total_reuse_rate = cross_run_stats.get("total_reuse_rate", 0.0)
        assert total_reuse_rate > 0, f"Expected total_reuse_rate > 0, got {total_reuse_rate}"
        
        # Verify that some records show reuse
        records_2 = []
        with jsonl_path_2.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    records_2.append(record)
        
        reused_records = [r for r in records_2 if r.get("crawl_method") == "reused"]
        assert len(reused_records) > 0, "Expected at least one reused record"
        
        # Check idempotency metadata in reused records
        for record in reused_records:
            extraction_metadata = record.get("extraction_metadata", {})
            idempotency_info = extraction_metadata.get("idempotency", {})
            
            assert "reused_from_run_id" in idempotency_info
            assert "original_crawl_timestamp" in idempotency_info
            assert "reuse_source" in idempotency_info
            assert idempotency_info["reuse_source"] in ["cross_run_index", "file_scan"]
    
    def test_e2e_different_order_same_content(self):
        """Test E2E: Same items in different order should still reuse content."""
        # First run
        run_dir_1 = self.output_root / "order_run_1"
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="order_run_1",
            paramhash6="order123",
            schema_version="1.0.0",
            input_file="test_input_order.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Second run with reversed order
        reversed_items = list(reversed(self.test_items))
        
        run_dir_2 = self.output_root / "order_run_2"
        run_dir_2.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_2, meta_path_2 = write_step2(
            out_dir=run_dir_2,
            run_id="order_run_2",
            paramhash6="order456",  # Different paramhash due to order change
            schema_version="1.0.0", 
            input_file="test_input_order_reversed.csv",
            items_step1=reversed_items,
            dry_run=False
        )
        
        # Load second run metadata
        with meta_path_2.open('r', encoding='utf-8') as f:
            meta_data_2 = json.load(f)
        
        # Should still have warm cache and reuse
        cross_run_stats = meta_data_2.get("cross_run_index_stats", {})
        assert cross_run_stats.get("cache_state") == "warm"
        
        # Should reuse content via cross-run index (not file scan due to different paramhash)
        index_reuse_rate = cross_run_stats.get("index_reuse_rate", 0.0)
        assert index_reuse_rate > 0, f"Expected index_reuse_rate > 0, got {index_reuse_rate}"
        
        # Verify reused records have cross_run_index source
        records_2 = []
        with jsonl_path_2.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    record = json.loads(line)
                    records_2.append(record)
        
        cross_run_reused = []
        for record in records_2:
            if record.get("crawl_method") == "reused":
                extraction_metadata = record.get("extraction_metadata", {})
                idempotency_info = extraction_metadata.get("idempotency", {})
                if idempotency_info.get("reuse_source") == "cross_run_index":
                    cross_run_reused.append(record)
        
        assert len(cross_run_reused) > 0, "Expected at least one cross-run index reused record"
    
    def test_e2e_stale_entries_not_reused(self):
        """Test E2E: Stale index entries should not be reused."""
        # Set very short max age for testing
        os.environ["INDEX_MAX_AGE_DAYS"] = "1"
        
        # Create fake old index entry
        index_dir = self.output_root / "index"
        index_dir.mkdir(parents=True, exist_ok=True)
        
        index_file = index_dir / "step2_url_index.jsonl"
        
        # Create stale entry (2 days ago)
        from datetime import datetime, timezone, timedelta
        stale_timestamp = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        
        stale_entry = {
            "canonical_url": "https://example.com/cross-run-test1",  # Same URL as test item
            "checksum_sha256": "stale123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456",
            "content_relpath": "st/stale123.txt.gz",
            "run_id": "stale_run",
            "fetched_at": stale_timestamp,
            "crawl_method": "live"
        }
        
        # Create fake content file
        stale_content_path = self.content_root / "st" / "stale123.txt.gz"
        stale_content_path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(stale_content_path, 'wt', encoding='utf-8') as f:
            f.write("Stale content")
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write(json.dumps(stale_entry, ensure_ascii=False) + "\n")
        
        # Run with stale index
        run_dir = self.output_root / "stale_test_run"
        run_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=run_dir,
            run_id="stale_test_run",
            paramhash6="stale123",
            schema_version="1.0.0",
            input_file="test_input_stale.csv",
            items_step1=[self.test_items[0]],  # Only first item (matches stale URL)
            dry_run=False
        )
        
        # Load metadata
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        # Stale entry should not be loaded (cold cache)
        cross_run_stats = meta_data.get("cross_run_index_stats", {})
        assert cross_run_stats.get("cache_state") == "cold"
        assert cross_run_stats.get("index_loaded_entries", 0) == 0
        
        # Should not reuse stale content
        assert cross_run_stats.get("index_reuse_rate", 0.0) == 0.0
    
    def test_e2e_missing_content_not_reused(self):
        """Test E2E: Index entries with missing content files should not be reused."""
        # Create index entry pointing to non-existent content
        index_dir = self.output_root / "index"
        index_dir.mkdir(parents=True, exist_ok=True)
        
        index_file = index_dir / "step2_url_index.jsonl"
        
        missing_entry = {
            "canonical_url": "https://example.com/cross-run-test1",  # Same URL as test item
            "checksum_sha256": "missing123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef",
            "content_relpath": "missing/file.txt.gz",  # File doesn't exist
            "run_id": "missing_run",
            "fetched_at": "2024-01-01T10:00:00Z",
            "crawl_method": "live"
        }
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write(json.dumps(missing_entry, ensure_ascii=False) + "\n")
        
        # Run with missing content index
        run_dir = self.output_root / "missing_test_run"
        run_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=run_dir,
            run_id="missing_test_run",
            paramhash6="missing123",
            schema_version="1.0.0",
            input_file="test_input_missing.csv",
            items_step1=[self.test_items[0]],  # Only first item
            dry_run=False
        )
        
        # Load metadata
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        # Entry with missing content should not be loaded
        cross_run_stats = meta_data.get("cross_run_index_stats", {})
        assert cross_run_stats.get("cache_state") == "cold"
        assert cross_run_stats.get("index_loaded_entries", 0) == 0
        
        # Should not reuse missing content
        assert cross_run_stats.get("index_reuse_rate", 0.0) == 0.0
    
    def test_e2e_force_recrawl_disables_reuse(self):
        """Test E2E: FORCE_RECRAWL=1 should disable all reuse including cross-run index."""
        # First run to populate index
        run_dir_1 = self.output_root / "force_run_1"
        run_dir_1.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_1, meta_path_1 = write_step2(
            out_dir=run_dir_1,
            run_id="force_run_1",
            paramhash6="force123",
            schema_version="1.0.0",
            input_file="test_input_force.csv",
            items_step1=self.test_items,
            dry_run=False
        )
        
        # Second run with FORCE_RECRAWL=1
        os.environ["FORCE_RECRAWL"] = "1"
        
        run_dir_2 = self.output_root / "force_run_2"
        run_dir_2.mkdir(parents=True, exist_ok=True)
        
        jsonl_path_2, meta_path_2 = write_step2(
            out_dir=run_dir_2,
            run_id="force_run_2", 
            paramhash6="force123",  # Same paramhash
            schema_version="1.0.0",
            input_file="test_input_force.csv",
            items_step1=self.test_items,  # Same items
            dry_run=False
        )
        
        # Load metadata
        with meta_path_2.open('r', encoding='utf-8') as f:
            meta_data_2 = json.load(f)
        
        # Should not reuse anything due to FORCE_RECRAWL
        cross_run_stats = meta_data_2.get("cross_run_index_stats", {})
        assert cross_run_stats.get("index_reuse_rate", 0.0) == 0.0
        assert cross_run_stats.get("total_reuse_rate", 0.0) == 0.0
        
        idempotency_stats = meta_data_2.get("idempotency_stats", {})
        assert idempotency_stats.get("force_recrawl", False) is True
        assert idempotency_stats.get("reused_records", 0) == 0
        assert idempotency_stats.get("new_fetches", 0) == len(self.test_items)