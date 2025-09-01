"""
Integration tests for CLI dry-run flow.

Tests complete end-to-end flow with real CSV input and subprocess execution.
"""
import pytest
import subprocess
import tempfile
import json
from pathlib import Path
import sys
import os

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.


@pytest.mark.integration
class TestCliDryRunFlow:
    """Test CLI integration with dry-run mode."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_cwd = Path.cwd()
        
        # Create minimal test CSV
        self.csv_path = self.temp_dir / "test_input.csv"
        csv_content = """ID,文章標題,文章URL,發布時間,來源,關鍵詞
1,Test Article One,example.com/article1,2025-09-01 10:00:00,TestSource,launch token
2,Test Article Two,https://example.com/article2,2025-09-01T11:00:00+00:00,TestSource,update news
3,Invalid Article,,2025-09-01 12:00:00,TestSource,news
"""
        self.csv_path.write_text(csv_content, encoding="utf-8")
        
        # Setup environment for testing
        self.test_env = os.environ.copy()
        self.test_env.update({
            "ENABLE_STEP1_AI": "0",  # Disable AI for deterministic testing
            "INPUT_TZ_FALLBACK": "+00:00",  # UTC fallback
            "PROCESSING_MODE": "test",
            "LAYER1_THRESHOLD": "7.5",
            "OUTPUT_ROOT": str(self.temp_dir / "output"),  # Isolate output
            "CONTENT_ROOT": str(self.temp_dir / "content"),  # Isolate content
            "LOGS_ROOT": str(self.temp_dir / "logs")  # Isolate logs
        })
    
    def teardown_method(self):
        """Cleanup test environment."""
        os.chdir(self.original_cwd)
    
    def test_dry_run_creates_output_files(self):
        """Test dry-run creates expected output files."""
        # Change to project directory to run CLI
        os.chdir(self.original_cwd)
        
        # Run CLI command
        cmd = [
            sys.executable, "run.py",
            "--input", str(self.csv_path),
            "--dry-run",
            "--format", "json"
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Should succeed
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        # Find output directory (should be in temp OUTPUT_ROOT)
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        assert output_base.exists()
        
        # Should have at least one run directory (may have previous runs)
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        assert len(run_dirs) >= 1
        
        # Get the most recent run directory
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        # Check expected output files exist
        step_files = list(run_dir.glob("step*.json")) + list(run_dir.glob("step*.jsonl"))
        project_files = list(run_dir.glob("projects_*.json"))
        meta_files = list(run_dir.glob("*.meta.json"))
        
        assert len(step_files) >= 2  # At least step1.json and step2.jsonl
        assert len(project_files) == 1  # projects_*.json
        assert len(meta_files) == 1  # step2_*.meta.json
    
    def test_dry_run_output_content_validity(self):
        """Test dry-run output files contain valid data."""
        # Change to project directory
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
        
        assert result.returncode == 0
        
        # Find and validate Step 1 output
        output_base = Path(self.test_env["OUTPUT_ROOT"])
        run_dirs = [d for d in output_base.iterdir() if d.is_dir() and not d.name == "examples"]
        run_dir = max(run_dirs, key=lambda x: x.stat().st_mtime)
        
        step1_file = next(run_dir.glob("step1_*.json"))
        with step1_file.open("r", encoding="utf-8") as f:
            step1_data = json.load(f)
        
        # Should have metadata and relevant_articles
        assert "metadata" in step1_data
        assert "relevant_articles" in step1_data
        
        # Should have processed articles from the test CSV
        articles = step1_data["relevant_articles"]
        assert len(articles) >= 1  # Should have at least some valid articles
        
        # Check basic structure of first article
        if articles:
            article1 = articles[0]
            assert "id" in article1
            assert "title" in article1
            assert "url" in article1
            assert "publish_time" in article1
            assert "relevance_score" in article1
            assert "urgency" in article1
            assert "confidence" in article1
    
    def test_dry_run_event_logging(self):
        """Test dry-run generates proper event logs."""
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
        
        assert result.returncode == 0
        
        # Check logs directory was created
        logs_dir = Path(self.test_env["LOGS_ROOT"])
        assert logs_dir.exists()
        
        # Should have at least one event log file (may have previous runs)
        event_files = list(logs_dir.glob("*.events.jsonl"))
        assert len(event_files) >= 1
        
        # Read and validate events
        event_file = event_files[0]
        lines = event_file.read_text(encoding="utf-8").strip().split("\n")
        
        # Should have multiple events
        assert len(lines) >= 3  # At least start, some processing, and end events
        
        # Each line should be valid JSON
        for line in lines:
            event = json.loads(line)
            assert "ts" in event
            assert "level" in event
            assert "event" in event
    
    def test_export_format_csv(self):
        """Test --export-format csv parameter is accepted."""
        os.chdir(self.original_cwd)
        
        cmd = [
            sys.executable, "run.py",
            "--input", str(self.csv_path),
            "--dry-run",
            "--export-format", "csv"
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Should succeed (CSV export may not be implemented yet)
        assert result.returncode == 0
    
    def test_missing_input_file_error(self):
        """Test CLI handles missing input file gracefully."""
        os.chdir(self.original_cwd)
        
        cmd = [
            sys.executable, "run.py",
            "--input", "/nonexistent/file.csv",
            "--dry-run"
        ]
        
        result = subprocess.run(
            cmd,
            env=self.test_env,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Should fail with appropriate error
        assert result.returncode != 0
        assert "not found" in result.stderr or "not found" in result.stdout
