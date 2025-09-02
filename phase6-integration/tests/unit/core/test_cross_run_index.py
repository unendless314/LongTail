"""
Unit tests for CrossRunIndex functionality.
"""

import pytest
import tempfile
import os
import json
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, mock_open

from src.phase6.core.cross_run_index import CrossRunIndex, IndexEntry, IndexStats


class TestCrossRunIndex:
    """Test cross-run deduplication index functionality."""
    
    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.output_root = Path(self.temp_dir) / "output"
        self.content_root = Path(self.temp_dir) / "content"
        
        # Set environment for testing
        self.original_env = os.environ.copy()
        os.environ["OUTPUT_ROOT"] = str(self.output_root)
        os.environ["CONTENT_ROOT"] = str(self.content_root)
        os.environ["ENABLE_CROSS_RUN_INDEX"] = "1"
        os.environ["INDEX_MAX_AGE_DAYS"] = "14"
        os.environ["INDEX_RETENTION_MONTHS"] = "6"
        os.environ["INDEX_ROTATE_MONTHLY"] = "1"
        os.environ["FORCE_RECRAWL"] = "0"
        
        # Create test content files
        self.create_test_content()
        
    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        os.environ.clear()
        os.environ.update(self.original_env)
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_test_content(self):
        """Create test content files."""
        import gzip
        
        # Create content files with known checksums
        test_contents = [
            ("abc123", "Test content 1"),
            ("def456", "Test content 2"),
            ("ghi789", "Test content 3")
        ]
        
        for checksum, content in test_contents:
            content_path = self.content_root / checksum[:2] / f"{checksum}.txt.gz"
            content_path.parent.mkdir(parents=True, exist_ok=True)
            
            with gzip.open(content_path, 'wt', encoding='utf-8') as f:
                f.write(content)
    
    def test_index_initialization_enabled(self):
        """Test index initialization when enabled."""
        index = CrossRunIndex(str(self.output_root))
        
        assert index.enabled is True
        assert index.max_age_days == 14
        assert index.retention_months == 6
        assert index.rotate_monthly is True
        assert index.stats.cache_state == "cold"
        assert len(index.url_index) == 0
        assert len(index.checksum_index) == 0
    
    def test_index_initialization_disabled(self):
        """Test index initialization when disabled."""
        os.environ["ENABLE_CROSS_RUN_INDEX"] = "0"
        
        index = CrossRunIndex(str(self.output_root))
        
        assert index.enabled is False
        
    def test_load_index_empty(self):
        """Test loading index when no files exist."""
        index = CrossRunIndex(str(self.output_root))
        index.load_index()
        
        assert index.stats.cache_state == "cold"
        assert index.stats.index_files_loaded == 0
        assert index.stats.index_loaded_entries == 0
    
    def test_load_index_with_entries(self):
        """Test loading index with valid entries."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create test index file
        index_file = index.index_dir / "step2_url_index.jsonl"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        recent_time1 = (now - timedelta(hours=1)).isoformat().replace('+00:00', 'Z')
        recent_time2 = (now - timedelta(hours=2)).isoformat().replace('+00:00', 'Z')
        
        test_entries = [
            {
                "canonical_url": "https://example.com/test1",
                "checksum_sha256": "abc123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456",
                "content_relpath": "ab/abc123.txt.gz",
                "run_id": "test_run_1",
                "fetched_at": recent_time1,
                "crawl_method": "live",
                "text_length": 100,
                "status": "success"
            },
            {
                "canonical_url": "https://example.com/test2",
                "checksum_sha256": "def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456abc123",
                "content_relpath": "de/def456.txt.gz",
                "run_id": "test_run_2",
                "fetched_at": recent_time2,
                "crawl_method": "crawl4ai",
                "text_length": 200,
                "status": "success"
            }
        ]
        
        # Create content files for the test entries
        for entry in test_entries:
            content_path = self.content_root / entry["content_relpath"]
            content_path.parent.mkdir(parents=True, exist_ok=True)
            import gzip
            with gzip.open(content_path, 'wt', encoding='utf-8') as f:
                f.write(f"Test content for {entry['canonical_url']}")
        
        with index_file.open('w', encoding='utf-8') as f:
            for entry in test_entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        
        index.load_index()
        
        assert index.stats.cache_state == "warm"
        assert index.stats.index_files_loaded == 1
        assert index.stats.index_loaded_entries == 2
        assert len(index.url_index) == 2
        assert len(index.checksum_index) == 2
    
    def test_load_index_skip_stale_entries(self):
        """Test that stale entries are skipped during loading."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create index file with stale entry
        index_file = index.index_dir / "step2_url_index.jsonl"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Create stale entry (older than INDEX_MAX_AGE_DAYS)
        stale_date = datetime.now(timezone.utc) - timedelta(days=20)
        stale_entry = {
            "canonical_url": "https://example.com/stale",
            "checksum_sha256": "stale123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456",
            "content_relpath": "st/stale123.txt.gz",
            "run_id": "stale_run",
            "fetched_at": stale_date.isoformat(),
            "crawl_method": "live"
        }
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write(json.dumps(stale_entry, ensure_ascii=False) + "\n")
        
        index.load_index()
        
        assert index.stats.cache_state == "cold"  # No valid entries
        assert index.stats.index_loaded_entries == 0
    
    def test_load_index_skip_missing_content(self):
        """Test that entries with missing content files are skipped."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create index file with entry pointing to non-existent content
        index_file = index.index_dir / "step2_url_index.jsonl"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        
        missing_entry = {
            "canonical_url": "https://example.com/missing",
            "checksum_sha256": "missing123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef",
            "content_relpath": "missing/missing123.txt.gz",  # File doesn't exist
            "run_id": "missing_run",
            "fetched_at": "2024-01-01T10:00:00Z",
            "crawl_method": "live"
        }
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write(json.dumps(missing_entry, ensure_ascii=False) + "\n")
        
        index.load_index()
        
        assert index.stats.cache_state == "cold"  # No valid entries
        assert index.stats.index_loaded_entries == 0
    
    def test_load_index_skip_empty_checksum(self):
        """Test that entries with empty checksums are skipped."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create index file with empty checksum entry
        index_file = index.index_dir / "step2_url_index.jsonl"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        
        empty_checksum = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        empty_entry = {
            "canonical_url": "https://example.com/empty",
            "checksum_sha256": empty_checksum,
            "content_relpath": "em/empty.txt.gz",
            "run_id": "empty_run",
            "fetched_at": "2024-01-01T10:00:00Z",
            "crawl_method": "live"
        }
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write(json.dumps(empty_entry, ensure_ascii=False) + "\n")
        
        index.load_index()
        
        assert index.stats.cache_state == "cold"  # No valid entries
        assert index.stats.index_loaded_entries == 0
    
    def test_lookup_by_url_hit(self):
        """Test successful URL lookup."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create test entry manually
        test_url = "https://example.com/test"
        test_checksum = "test123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456"
        
        entry = IndexEntry(
            canonical_url=test_url,
            checksum_sha256=test_checksum,
            content_relpath="te/test123.txt.gz",
            run_id="test_run",
            fetched_at="2024-01-01T10:00:00Z",
            crawl_method="live"
        )
        
        index.url_index[test_url] = entry
        
        result = index.lookup_by_url(test_url)
        
        assert result is not None
        assert result.canonical_url == test_url
        assert result.checksum_sha256 == test_checksum
        assert index.stats.index_hits == 1
    
    def test_lookup_by_url_miss(self):
        """Test URL lookup miss."""
        index = CrossRunIndex(str(self.output_root))
        
        result = index.lookup_by_url("https://example.com/nonexistent")
        
        assert result is None
        assert index.stats.index_hits == 0
    
    def test_lookup_by_checksum_hit(self):
        """Test successful checksum lookup."""
        index = CrossRunIndex(str(self.output_root))
        
        test_checksum = "test123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456"
        
        entry = IndexEntry(
            canonical_url="https://example.com/test",
            checksum_sha256=test_checksum,
            content_relpath="te/test123.txt.gz",
            run_id="test_run",
            fetched_at="2024-01-01T10:00:00Z",
            crawl_method="live"
        )
        
        index.checksum_index[test_checksum] = entry
        
        result = index.lookup_by_checksum(test_checksum)
        
        assert result is not None
        assert result.checksum_sha256 == test_checksum
        assert index.stats.index_hits == 1
    
    def test_add_entry(self):
        """Test adding entry to delta."""
        index = CrossRunIndex(str(self.output_root))
        
        index.add_entry(
            url="https://example.com/new",
            checksum_sha256="new123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456",
            content_relpath="ne/new123.txt.gz",
            run_id="new_run",
            crawl_method="live",
            text_length=150
        )
        
        assert len(index.delta_entries) == 1
        
        delta_entry = index.delta_entries[0]
        assert delta_entry.canonical_url == "https://example.com/new"
        assert delta_entry.text_length == 150
        assert delta_entry.status == "success"  # Default
    
    def test_add_entry_disabled(self):
        """Test that adding entries is skipped when disabled."""
        os.environ["ENABLE_CROSS_RUN_INDEX"] = "0"
        index = CrossRunIndex(str(self.output_root))
        
        index.add_entry(
            url="https://example.com/disabled",
            checksum_sha256="disabled123",
            content_relpath="di/disabled.txt.gz",
            run_id="disabled_run",
            crawl_method="live"
        )
        
        assert len(index.delta_entries) == 0
    
    def test_flush_delta_success(self):
        """Test successful delta flush."""
        index = CrossRunIndex(str(self.output_root))
        
        # Add test entry to delta
        index.add_entry(
            url="https://example.com/flush",
            checksum_sha256="flush123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456",
            content_relpath="fl/flush123.txt.gz",
            run_id="flush_run",
            crawl_method="live"
        )
        
        run_dir = self.output_root / "test_run"
        run_dir.mkdir(parents=True, exist_ok=True)
        
        success = index.flush_delta(run_dir)
        
        assert success is True
        
        # Check delta file was created
        delta_file = run_dir / "index.delta.jsonl"
        assert delta_file.exists()
        
        # Check global index was updated (considering monthly rotation)
        index_files = list(index.index_dir.glob("step2_url_index*.jsonl"))
        assert len(index_files) > 0, "Expected at least one index file to be created"
        
        # Verify content in any of the index files
        content_found = False
        for index_file in index_files:
            with index_file.open('r', encoding='utf-8') as f:
                content = f.read().strip()
                if "https://example.com/flush" in content and "flush123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef456" in content:
                    content_found = True
                    break
        assert content_found, "Expected content not found in any index file"
    
    def test_flush_delta_empty(self):
        """Test flushing empty delta."""
        index = CrossRunIndex(str(self.output_root))
        
        run_dir = self.output_root / "empty_run"
        run_dir.mkdir(parents=True, exist_ok=True)
        
        success = index.flush_delta(run_dir)
        
        assert success is True  # Should succeed but do nothing
        
        delta_file = run_dir / "index.delta.jsonl"
        assert not delta_file.exists()
    
    def test_should_force_recrawl_false(self):
        """Test force recrawl check when disabled."""
        index = CrossRunIndex(str(self.output_root))
        
        assert index.should_force_recrawl() is False
    
    def test_should_force_recrawl_true(self):
        """Test force recrawl check when enabled."""
        os.environ["FORCE_RECRAWL"] = "1"
        index = CrossRunIndex(str(self.output_root))
        
        assert index.should_force_recrawl() is True
    
    def test_get_stats(self):
        """Test statistics retrieval."""
        index = CrossRunIndex(str(self.output_root))
        
        # Simulate some activity
        index.stats.index_loaded_entries = 5
        index.stats.index_files_loaded = 2
        index.stats.cache_state = "warm"
        index.stats.index_hits = 3
        
        stats = index.get_stats()
        
        assert stats["index_loaded_entries"] == 5
        assert stats["index_files_loaded"] == 2
        assert stats["cache_state"] == "warm"
        assert stats["index_hits"] == 3
    
    def test_record_stats_methods(self):
        """Test new statistics recording methods."""
        index = CrossRunIndex(str(self.output_root))
        
        # Test recording file scan hits
        index.record_file_scan_hit()
        index.record_file_scan_hit()
        assert index.stats.file_scan_hits == 2
        
        # Test recording fetches
        index.record_fetch()
        index.record_fetch()
        index.record_fetch()
        assert index.stats.fetches == 3
        
        # Verify stats are included in get_stats()
        stats = index.get_stats()
        assert stats["file_scan_hits"] == 2
        assert stats["fetches"] == 3
    
    def test_load_index_with_comments_and_blank_lines(self):
        """Test loading index file with comments and blank lines."""
        index = CrossRunIndex(str(self.output_root))
        
        # Create index file with comments and blank lines
        index_file = index.index_dir / "step2_url_index.jsonl"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        
        from datetime import datetime, timezone
        recent_time = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat().replace('+00:00', 'Z')
        
        test_entry = {
            "canonical_url": "https://example.com/comment_test",
            "checksum_sha256": "comment123def456ghi789jkl012mno345pqr678stu901vwx234yzabcdef",
            "content_relpath": "co/comment123.txt.gz",
            "run_id": "comment_run",
            "fetched_at": recent_time,
            "crawl_method": "live"
        }
        
        # Create content file
        content_path = self.content_root / test_entry["content_relpath"]
        content_path.parent.mkdir(parents=True, exist_ok=True)
        import gzip
        with gzip.open(content_path, 'wt', encoding='utf-8') as f:
            f.write("Test content with comments")
        
        with index_file.open('w', encoding='utf-8') as f:
            f.write("# This is a comment\n")
            f.write("\n")  # Blank line
            f.write(json.dumps(test_entry, ensure_ascii=False) + "\n")
            f.write("# Another comment\n")
            f.write("\n")  # Another blank line
        
        index.load_index()
        
        assert index.stats.cache_state == "warm"
        assert index.stats.index_loaded_entries == 1
        assert "https://example.com/comment_test" in index.url_index