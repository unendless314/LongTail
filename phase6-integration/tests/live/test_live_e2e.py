"""
Live End-to-End tests for Phase 6 crawling functionality.

These tests use a local HTTP server to test actual network behavior
without external dependencies. Gated by @pytest.mark.live.

To run: pytest -m live tests/test_live_e2e.py
"""

import pytest
import tempfile
import os
import time
from pathlib import Path
from tests.fixtures.http_server import start_fixture_server
from src.phase6.core.crawler import create_fetcher
from src.phase6.core.extract import create_extractor
from src.phase6.writers.step_writers import write_step2


@pytest.mark.live
class TestLiveE2E:
    """Live E2E tests using local HTTP fixture server."""
    
    def setup_method(self):
        """Set up test environment with fixture server."""
        self.server = start_fixture_server()
        self.base_url = self.server.base_url
        
        # Set up temporary environment
        self.temp_dir = tempfile.mkdtemp()
        self.original_env = os.environ.copy()
        
        # Configure environment for live testing
        os.environ.update({
            "OUTPUT_ROOT": str(Path(self.temp_dir) / "output"),
            "CONTENT_ROOT": str(Path(self.temp_dir) / "content"),
            "CRAWL_MODE": "live",
            "CRAWL_TIMEOUT_S": "5",
            "MAX_HTML_BYTES": "50000",
            "USER_AGENT": "Phase6Crawler/1.0 (Test)",
            "FORCE_RECRAWL": "1"  # Disable idempotency for cleaner tests
        })
    
    def teardown_method(self):
        """Clean up test environment."""
        self.server.stop()
        
        # Restore environment
        os.environ.clear()
        os.environ.update(self.original_env)
        
        # Clean up temp directory
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_live_crawl_success_path(self):
        """Test successful crawling with CRAWL_MODE=live."""
        # Create test item pointing to fixture server
        test_items = [{
            "id": 1,
            "title": "Test DeFi Project",
            "url": f"{self.base_url}/defi-project",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 8.0,
            "urgency": "normal",
            "confidence": "high",
            "project_name": "DeFi Protocol"
        }]
        
        # Run Step 2 processing
        out_dir = Path(self.temp_dir) / "output" / "test_run"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_live_success",
            paramhash6="live01",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        
        # Verify output files exist
        assert jsonl_path.exists()
        assert meta_path.exists()
        
        # Load and verify JSONL content
        import json
        records = []
        with jsonl_path.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        
        assert len(records) == 1
        record = records[0]
        
        # Verify successful crawl
        assert record["crawl_success"] is True
        assert record["crawl_method"] == "live"
        assert record["text_length"] > 0
        assert record["checksum_sha256"] != "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        
        # Verify extraction metadata includes live crawl info
        extraction_meta = record["extraction_metadata"]
        assert extraction_meta["final_url"].startswith(self.base_url)
        assert extraction_meta["status_code"] == 200
        assert extraction_meta["duration_ms"] > 0
        assert extraction_meta["bytes_downloaded"] > 0
        assert extraction_meta["fetch_status"] == "success"
        
        # Verify content was actually crawled (should contain "DeFi")
        content_path = Path(record["content_path"])
        assert content_path.exists()
        
        import gzip
        with gzip.open(content_path, 'rt', encoding='utf-8') as f:
            content = f.read()
        assert "DeFi" in content
        assert "defiprotocol.io" in content
    
    def test_robots_txt_respect(self):
        """Test that RESPECT_ROBOTS_TXT=1 blocks access to disallowed paths."""
        os.environ["RESPECT_ROBOTS_TXT"] = "1"
        
        # Create test item pointing to blocked content
        test_items = [{
            "id": 1,
            "title": "Blocked Content Test",
            "url": f"{self.base_url}/blocked",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Blocked Project"
        }]
        
        # Run Step 2 processing
        out_dir = Path(self.temp_dir) / "output" / "test_robots"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_robots_block",
            paramhash6="robots1",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        
        # Load record
        import json
        with jsonl_path.open('r', encoding='utf-8') as f:
            record = json.loads(f.readline().strip())
        
        # Should be blocked by robots.txt
        assert record["crawl_success"] is False
        extraction_meta = record["extraction_metadata"]
        assert extraction_meta["robots_allowed"] is False
        assert extraction_meta["fetch_status"] == "robots_blocked"
        
        # Content should be empty
        assert record["text_length"] == 0
        assert record["checksum_sha256"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    
    def test_robots_txt_ignore(self):
        """Test that RESPECT_ROBOTS_TXT=0 allows access to disallowed paths."""
        os.environ["RESPECT_ROBOTS_TXT"] = "0"
        
        # Same test as above but should succeed
        test_items = [{
            "id": 1,
            "title": "Blocked Content Test",
            "url": f"{self.base_url}/blocked",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Blocked Project"
        }]
        
        out_dir = Path(self.temp_dir) / "output" / "test_robots_ignore"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_robots_ignore",
            paramhash6="robots0",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        
        # Load record
        import json
        with jsonl_path.open('r', encoding='utf-8') as f:
            record = json.loads(f.readline().strip())
        
        # Should succeed despite robots.txt
        assert record["crawl_success"] is True
        extraction_meta = record["extraction_metadata"]
        # When robots checking is disabled, robots_allowed should be True
        assert extraction_meta["robots_allowed"] is True
        assert extraction_meta["fetch_status"] == "success"
        
        # Should have content
        assert record["text_length"] > 0
        # Content files are gzip-compressed; read via gzip
        import gzip
        with gzip.open(Path(record["content_path"]), 'rt', encoding='utf-8') as f:
            content = f.read()
        assert "blocked by robots.txt" in content
    
    def test_timeout_handling(self):
        """Test timeout handling for slow responses."""
        os.environ["CRAWL_TIMEOUT_S"] = "1"  # Very short timeout
        
        test_items = [{
            "id": 1,
            "title": "Timeout Test",
            "url": f"{self.base_url}/slow?delay=3",  # 3 second delay > 1 second timeout
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Slow Project"
        }]
        
        out_dir = Path(self.temp_dir) / "output" / "test_timeout"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        start_time = time.time()
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_timeout",
            paramhash6="timeout1",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        end_time = time.time()
        
        # Should timeout quickly (within reasonable margin)
        assert (end_time - start_time) < 5.0  # Should not wait full 3 seconds
        
        # Load record
        import json
        with jsonl_path.open('r', encoding='utf-8') as f:
            record = json.loads(f.readline().strip())
        
        # Should fail with timeout
        assert record["crawl_success"] is False
        extraction_meta = record["extraction_metadata"]
        assert extraction_meta["fetch_status"] == "timeout"
        assert record["text_length"] == 0
    
    def test_large_content_size_limit(self):
        """Test handling of content exceeding MAX_HTML_BYTES."""
        os.environ["MAX_HTML_BYTES"] = "10000"  # 10KB limit
        
        # Request content larger than limit
        test_items = [{
            "id": 1,
            "title": "Large Content Test",
            "url": f"{self.base_url}/large?size=50000",  # 50KB > 10KB limit
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Large Project"
        }]
        
        out_dir = Path(self.temp_dir) / "output" / "test_large"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_large",
            paramhash6="large01",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        
        # Load record
        import json
        with jsonl_path.open('r', encoding='utf-8') as f:
            record = json.loads(f.readline().strip())
        
        # Should fail with too_large status
        assert record["crawl_success"] is False
        extraction_meta = record["extraction_metadata"]
        assert extraction_meta["fetch_status"] == "too_large"
        assert record["text_length"] == 0
    
    def test_redirect_following(self):
        """Test that redirects are followed correctly."""
        test_items = [{
            "id": 1,
            "title": "Redirect Test",
            "url": f"{self.base_url}/redirect?target=/defi-project&steps=2",  # 2-step redirect
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 8.0,
            "urgency": "normal",
            "confidence": "high",
            "project_name": "Redirect Project"
        }]
        
        out_dir = Path(self.temp_dir) / "output" / "test_redirect"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_redirect",
            paramhash6="redir01",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        
        # Load record
        import json
        with jsonl_path.open('r', encoding='utf-8') as f:
            record = json.loads(f.readline().strip())
        
        # Should successfully follow redirects
        assert record["crawl_success"] is True
        extraction_meta = record["extraction_metadata"]
        assert extraction_meta["status_code"] == 200
        assert extraction_meta["final_url"].endswith("/defi-project")  # Should end at final destination
        assert extraction_meta["fetch_status"] == "success"
        
        # Should have content from final destination
        assert record["text_length"] > 0
        content_path = Path(record["content_path"])
        
        import gzip
        with gzip.open(content_path, 'rt', encoding='utf-8') as f:
            content = f.read()
        assert "Revolutionary DeFi Protocol" in content
    
    def test_http_error_status_handling(self):
        """Test handling of various HTTP error status codes."""
        error_codes = [403, 404, 500]
        
        for status_code in error_codes:
            test_items = [{
                "id": status_code,
                "title": f"HTTP {status_code} Test",
                "url": f"{self.base_url}/status/{status_code}",
                "publish_time": "2024-01-01T10:00:00Z",
                "source": "test",
                "relevance_score": 7.0,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": f"Error{status_code} Project"
            }]
            
            out_dir = Path(self.temp_dir) / "output" / f"test_error_{status_code}"
            out_dir.mkdir(parents=True, exist_ok=True)
            
            jsonl_path, meta_path = write_step2(
                out_dir=out_dir,
                run_id=f"test_error_{status_code}",
                paramhash6=f"err{status_code}",
                schema_version="1.0.0",
                input_file="test_input.json",
                items_step1=test_items,
                dry_run=False
            )
            
            # Load record
            import json
            with jsonl_path.open('r', encoding='utf-8') as f:
                record = json.loads(f.readline().strip())
            
            # Should handle errors appropriately
            assert record["crawl_success"] is False
            extraction_meta = record["extraction_metadata"]
            assert extraction_meta["status_code"] == status_code
            
            # Map status codes to expected fetch_status
            if status_code == 403:
                expected_status = "forbidden"
            elif status_code == 404:
                expected_status = "not_found"
            elif status_code == 500:
                # LiveFetcher maps other HTTP errors to unknown_error
                expected_status = "unknown_error"
            
            assert extraction_meta["fetch_status"] == expected_status
    
    def test_concurrent_live_crawling(self):
        """Test concurrent crawling with multiple URLs."""
        os.environ["CONCURRENT_REQUESTS"] = "3"
        
        # Create multiple test items
        test_items = [
            {
                "id": 1,
                "title": "DeFi Project",
                "url": f"{self.base_url}/defi-project",
                "publish_time": "2024-01-01T10:00:00Z",
                "source": "test",
                "relevance_score": 8.0,
                "urgency": "normal",
                "confidence": "high",
                "project_name": "DeFi Protocol"
            },
            {
                "id": 2,
                "title": "Layer 2 Update",
                "url": f"{self.base_url}/layer2-update",
                "publish_time": "2024-01-01T11:00:00Z",
                "source": "test",
                "relevance_score": 7.5,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": "Layer Two"
            },
            {
                "id": 3,
                "title": "Test Server Root",
                "url": f"{self.base_url}/",
                "publish_time": "2024-01-01T12:00:00Z",
                "source": "test",
                "relevance_score": 6.0,
                "urgency": "low",
                "confidence": "low",
                "project_name": "Test Server"
            }
        ]
        
        out_dir = Path(self.temp_dir) / "output" / "test_concurrent"
        out_dir.mkdir(parents=True, exist_ok=True)
        
        start_time = time.time()
        jsonl_path, meta_path = write_step2(
            out_dir=out_dir,
            run_id="test_concurrent",
            paramhash6="conc01",
            schema_version="1.0.0",
            input_file="test_input.json",
            items_step1=test_items,
            dry_run=False
        )
        end_time = time.time()
        
        # Load all records
        import json
        records = []
        with jsonl_path.open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        
        assert len(records) == 3
        
        # All should be successful
        for record in records:
            assert record["crawl_success"] is True
            assert record["text_length"] > 0
        
        # Load metadata to verify concurrent processing
        with meta_path.open('r', encoding='utf-8') as f:
            meta_data = json.load(f)
        
        processing_stats = meta_data["processing_stats"]
        assert processing_stats["total_processed"] == 3
        assert processing_stats["successful_crawls"] == 3
        assert processing_stats["failed_crawls"] == 0
        assert processing_stats["concurrent_workers"] == 3
        assert processing_stats["processing_mode"] == "concurrent"
        
        # Should be faster than sequential (rough check)
        assert (end_time - start_time) < 10.0  # Should complete quickly with concurrency
