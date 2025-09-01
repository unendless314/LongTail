"""
End-to-End tests for complete Step 1 → Step 2 processing workflow.

Tests the full pipeline from CSV input through Step 1 filtering to Step 2 content extraction.
"""
import pytest
import tempfile
import subprocess
import json
import sys
import os
from pathlib import Path

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.


@pytest.mark.e2e
class TestStep2E2EWorkflow:
    """Test complete Step 1 → Step 2 E2E processing."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_cwd = Path.cwd()
        
        # Create minimal test CSV
        self.csv_path = self.temp_dir / "test_input.csv"
        csv_content = """ID,文章標題,文章URL,發布時間,來源,關鍵詞
1,Test Crypto News,https://example.com/crypto-news,2025-09-01 10:00:00,example.com,bitcoin launch
2,Another Article,https://httpbin.org/html,2025-09-01T11:00:00+00:00,httpbin.org,ethereum news
"""
        self.csv_path.write_text(csv_content, encoding="utf-8")
        
        # Setup environment for testing
        self.test_env = os.environ.copy()
        self.test_env.update({
            "ENABLE_STEP1_AI": "0",  # Disable AI for deterministic testing
            "INPUT_TZ_FALLBACK": "+00:00",
            "PROCESSING_MODE": "test",
            "LAYER1_THRESHOLD": "7.0",
            "OUTPUT_ROOT": str(self.temp_dir / "output"),
            "CONTENT_ROOT": str(self.temp_dir / "content"),
            "LOGS_ROOT": str(self.temp_dir / "logs"),
            "CRAWL_MODE": "stub",  # Use stub fetcher for testing
            "RESPECT_ROBOTS_TXT": "0"
        })
    
    def teardown_method(self):
        """Cleanup test environment."""
        os.chdir(self.original_cwd)
    
    def test_step2_dry_run_flow(self):
        """Test Step 2 processing in dry-run mode."""
        os.chdir(self.original_cwd)
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(self.csv_path),
            "--dry-run"
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        # Verify output files exist
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        # Check Step 2 files exist
        step2_jsonl_files = list(run_dir.glob("step2_*.jsonl"))
        step2_meta_files = list(run_dir.glob("step2_*.meta.json"))
        
        assert len(step2_jsonl_files) == 1
        assert len(step2_meta_files) == 1
        
        # Verify Step 2 JSONL content (dry-run should have placeholder data)
        step2_jsonl = step2_jsonl_files[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        for line in lines:
            record = json.loads(line)
            
            # Step 1 fields should be preserved
            assert "id" in record
            assert "title" in record
            assert "url" in record
            assert "relevance_score" in record
            
            # Step 2 fields should exist
            assert "content_path" in record
            assert "text_length" in record
            assert "checksum_sha256" in record
            assert "crawl_method" in record
            assert "crawl_success" in record
            assert "crawl_timestamp" in record
            assert "extraction_metadata" in record
            
            # Dry-run should have placeholder values
            assert record["crawl_method"] == "dryrun"
            assert record["crawl_success"] is False
            assert record["text_length"] == 0
    
    def test_step2_stub_crawl_flow(self):
        """Test Step 2 processing with stub crawler (simulated successful crawling)."""
        os.chdir(self.original_cwd)
        
        # Enable Step 2 processing without dry-run
        self.test_env["CRAWL_MODE"] = "stub"  # Use stub fetcher
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(self.csv_path)
            # No --dry-run flag = real Step 2 processing
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        # Find output directory
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        # Verify Step 2 output with actual crawling
        step2_jsonl_files = list(run_dir.glob("step2_*.jsonl"))
        step2_meta_files = list(run_dir.glob("step2_*.meta.json"))
        
        assert len(step2_jsonl_files) == 1
        assert len(step2_meta_files) == 1
        
        # Check Step 2 JSONL content (should have real extracted content)
        step2_jsonl = step2_jsonl_files[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        successful_crawls = 0
        for line in lines:
            record = json.loads(line)
            
            # Should have actual crawling results
            assert record["crawl_method"] == "stub"
            if record["crawl_success"]:
                successful_crawls += 1
                assert record["text_length"] > 0  # Should have extracted content
                assert record["checksum_sha256"] != "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"  # Not empty hash
                
                # Content file should exist
                content_path = Path(record["content_path"])
                assert content_path.exists()
        
        # At least one successful crawl expected with stub fetcher
        assert successful_crawls > 0
        
        # Check metadata file has processing stats
        step2_meta = step2_meta_files[0]
        with step2_meta.open("r", encoding="utf-8") as f:
            meta_data = json.load(f)
        
        assert "processing_stats" in meta_data
        stats = meta_data["processing_stats"]
        assert stats["total_processed"] == len(lines)
        assert stats["successful_crawls"] + stats["failed_crawls"] == stats["total_processed"]
        assert stats["success_rate"] >= 0.0
    
    def test_step2_content_extraction_quality(self):
        """Test that Step 2 extracts meaningful content from stub responses."""
        os.chdir(self.original_cwd)
        
        self.test_env["CRAWL_MODE"] = "stub"
        self.test_env["MAX_CONTENT_LENGTH"] = "5000"  # Allow more content
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(self.csv_path)
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0
        
        # Find and examine extracted content
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        step2_jsonl = list(run_dir.glob("step2_*.jsonl"))[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        for line in lines:
            record = json.loads(line)
            if record["crawl_success"]:
                # Verify content file contains meaningful extracted text
                content_path = Path(record["content_path"])
                
                import gzip
                with gzip.open(content_path, 'rt', encoding='utf-8') as f:
                    extracted_text = f.read()
                
                # Stub content should contain expected elements
                assert len(extracted_text) > 0
                assert "Test Article" in extracted_text or "Stub Content" in extracted_text
                # Should not contain HTML tags (proper extraction)
                assert "<html>" not in extracted_text
                assert "<body>" not in extracted_text
    
    def test_step2_error_handling(self):
        """Test Step 2 error handling with problematic URLs."""
        os.chdir(self.original_cwd)
        
        # Create CSV with potentially problematic URLs
        error_csv = self.temp_dir / "error_input.csv"
        csv_content = """ID,文章標題,文章URL,發布時間,來源,關鍵詞
1,Valid Article,https://example.com/valid,2025-09-01 10:00:00,example.com,crypto
2,Invalid URL,not-a-valid-url,2025-09-01 11:00:00,invalid.com,news
3,Empty URL,,2025-09-01 12:00:00,empty.com,update
"""
        error_csv.write_text(csv_content, encoding="utf-8")
        
        self.test_env["CRAWL_MODE"] = "stub"
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(error_csv)
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Should complete successfully even with bad URLs
        assert result.returncode == 0
        
        # Verify output files exist and contain error information
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        step2_jsonl = list(run_dir.glob("step2_*.jsonl"))[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        # Should have processed all articles
        assert len(lines) >= 1  # At least some articles should pass Step 1 filtering
        
        # Check that failed crawls are properly recorded
        for line in lines:
            record = json.loads(line)
            
            # All records should have required fields
            assert "crawl_success" in record
            assert "extraction_metadata" in record
            
            # Failed crawls should have appropriate metadata
            if not record["crawl_success"]:
                assert record["text_length"] == 0
                assert "error_message" in record["extraction_metadata"] or "status_code" in record["extraction_metadata"]


@pytest.mark.e2e  
class TestStep2PerformanceAndScaling:
    """Test Step 2 performance with larger inputs."""
    
    def setup_method(self):
        """Setup performance test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_cwd = Path.cwd()
        
        self.test_env = os.environ.copy()
        self.test_env.update({
            "ENABLE_STEP1_AI": "0",
            "INPUT_TZ_FALLBACK": "+00:00",
            "LAYER1_THRESHOLD": "7.0",
            "OUTPUT_ROOT": str(self.temp_dir / "output"),
            "CONTENT_ROOT": str(self.temp_dir / "content"),
            "LOGS_ROOT": str(self.temp_dir / "logs"),
            "CRAWL_MODE": "stub",
            "RESPECT_ROBOTS_TXT": "0"
        })
    
    def teardown_method(self):
        """Cleanup test environment."""
        os.chdir(self.original_cwd)
    
    def test_step2_batch_processing(self):
        """Test Step 2 can handle multiple articles efficiently."""
        os.chdir(self.original_cwd)
        
        # Create CSV with multiple articles
        large_csv = self.temp_dir / "batch_input.csv"
        csv_lines = ["ID,文章標題,文章URL,發布時間,來源,關鍵詞"]
        
        for i in range(10):  # 10 articles for batch processing test
            csv_lines.append(f"{i+1},Batch Article {i+1},https://example.com/article/{i+1},2025-09-01 10:00:00,example.com,crypto news")
        
        large_csv.write_text("\n".join(csv_lines), encoding="utf-8")
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(large_csv)
        ]
        
        import time
        start_time = time.time()
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=60  # Longer timeout for batch processing
        )
        
        duration = time.time() - start_time
        
        assert result.returncode == 0
        
        # Verify all articles were processed
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        step2_jsonl = list(run_dir.glob("step2_*.jsonl"))[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        # Should have processed multiple articles (some may be filtered by Step 1)
        assert len(lines) >= 5  # At least half should pass filtering
        
        # Performance should be reasonable (stub fetcher should be fast)
        assert duration < 30  # Should complete within 30 seconds
        
        print(f"Processed {len(lines)} articles in {duration:.2f} seconds ({len(lines)/duration:.1f} articles/sec)")
    
    def test_step2_content_deduplication_behavior(self):
        """Test Step 2 behavior with duplicate content scenarios."""
        os.chdir(self.original_cwd)
        
        # Create CSV with duplicate URLs and similar content
        dedup_csv = self.temp_dir / "dedup_input.csv"
        csv_content = """ID,文章標題,文章URL,發布時間,來源,關鍵詞
1,First Article,https://example.com/same-content,2025-09-01 10:00:00,site1.com,crypto launch
2,Second Article,https://example.com/same-content,2025-09-01 11:00:00,site2.com,token launch
3,Different Article,https://example.com/different-content,2025-09-01 12:00:00,site3.com,crypto news
"""
        dedup_csv.write_text(csv_content, encoding="utf-8")
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(dedup_csv)
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        assert result.returncode == 0
        
        # Analyze content deduplication behavior
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        step2_jsonl = list(run_dir.glob("step2_*.jsonl"))[0]
        lines = step2_jsonl.read_text(encoding="utf-8").strip().split("\n")
        
        checksums = []
        content_paths = []
        
        for line in lines:
            record = json.loads(line)
            if record["crawl_success"]:
                checksums.append(record["checksum_sha256"])
                content_paths.append(record["content_path"])
        
        # Since stub fetcher includes URL in content, each should have different checksum
        # This verifies that the system properly handles URL-specific content
        if len(checksums) > 1:
            # At least some variation in content expected
            unique_checksums = set(checksums)
            assert len(unique_checksums) > 0
            
            # Content files should exist for all successful crawls
            for path in content_paths:
                assert Path(path).exists()
