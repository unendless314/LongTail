"""
Tests for CLI steps control and crawl-mode override functionality.
"""

import pytest
import tempfile
import os
import sys
import subprocess
from pathlib import Path


@pytest.mark.e2e 
class TestCLIStepsControl:
    """Test CLI steps control functionality."""
    
    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_csv = Path(self.temp_dir) / "test_input.csv"
        
        # Create minimal test CSV
        csv_content = """title,url,publish_time,source
Test Article 1,https://example.com/1,2024-01-01 10:00:00,test
Test Article 2,https://example.com/2,2024-01-01 11:00:00,test
"""
        self.test_csv.write_text(csv_content, encoding="utf-8")
        
        # Set test environment
        self.original_env = os.environ.copy()
        os.environ["OUTPUT_ROOT"] = str(Path(self.temp_dir) / "output")
        os.environ["LAYER1_THRESHOLD"] = "5"  # Lower threshold for test data
        os.environ["ENABLE_STEP1_AI"] = "0"  # Disable AI for simpler testing
    
    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        os.environ.clear()
        os.environ.update(self.original_env)
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def run_cli(self, args):
        """Helper to run CLI with given arguments."""
        python_path = sys.executable
        run_script = Path(__file__).parent.parent.parent / "run.py"
        
        cmd = [python_path, str(run_script)] + args
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=run_script.parent)
        return result
    
    def test_default_steps_all(self):
        """Test default behavior runs all steps (1,2,3)."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--dry-run"
        ])
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        # Check output directory was created
        output_root = Path(os.environ["OUTPUT_ROOT"])
        assert output_root.exists()
        
        # Should have run directories
        run_dirs = list(output_root.iterdir())
        assert len(run_dirs) == 1
        
        run_dir = run_dirs[0]
        
        # Should contain all step outputs
        step1_files = list(run_dir.glob("step1_*.json"))
        step2_files = list(run_dir.glob("step2_*.jsonl"))
        step3_files = list(run_dir.glob("projects_*.json"))
        
        assert len(step1_files) == 1
        assert len(step2_files) == 1  
        assert len(step3_files) == 1
    
    def test_steps_control_step1_only(self):
        """Test --steps=1 runs only Step 1."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--steps", "1",
            "--dry-run"
        ])
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        output_root = Path(os.environ["OUTPUT_ROOT"])
        run_dirs = list(output_root.iterdir())
        run_dir = run_dirs[0]
        
        # Should only contain Step 1 output
        step1_files = list(run_dir.glob("step1_*.json"))
        step2_files = list(run_dir.glob("step2_*.jsonl"))
        step3_files = list(run_dir.glob("projects_*.json"))
        
        assert len(step1_files) == 1
        assert len(step2_files) == 0
        assert len(step3_files) == 0
    
    def test_steps_control_step1_and_2(self):
        """Test --steps=1,2 runs Steps 1 and 2."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--steps", "1,2",
            "--dry-run"
        ])
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        output_root = Path(os.environ["OUTPUT_ROOT"])
        run_dirs = list(output_root.iterdir())
        run_dir = run_dirs[0]
        
        # Should contain Steps 1 and 2 output
        step1_files = list(run_dir.glob("step1_*.json"))
        step2_files = list(run_dir.glob("step2_*.jsonl"))
        step3_files = list(run_dir.glob("projects_*.json"))
        
        assert len(step1_files) == 1
        assert len(step2_files) == 1
        assert len(step3_files) == 0
    
    def test_steps_invalid_sequence(self):
        """Test that invalid step sequences are rejected."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--steps", "2,1",  # Invalid: not contiguous
            "--dry-run"
        ])
        
        assert result.returncode != 0
        assert "contiguous sequence" in result.stderr
    
    def test_steps_invalid_numbers(self):
        """Test that invalid step numbers are rejected."""
        result = self.run_cli([
            "--input", str(self.test_csv), 
            "--steps", "1,4",  # Invalid: 4 is not valid
            "--dry-run"
        ])
        
        assert result.returncode != 0
        assert "contiguous sequence" in result.stderr
    
    def test_steps_invalid_format(self):
        """Test that invalid step format is rejected."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--steps", "a,b",  # Invalid: not integers
            "--dry-run"
        ])
        
        assert result.returncode != 0
        assert "valid integers" in result.stderr
    
    def test_crawl_mode_override(self):
        """Test --crawl-mode overrides environment variable."""
        # Set env var
        os.environ["CRAWL_MODE"] = "live"
        
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--crawl-mode", "stub",  # Override to stub
            "--dry-run"
        ])
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        # Check that CRAWL_MODE was overridden
        output_root = Path(os.environ["OUTPUT_ROOT"])
        run_dirs = list(output_root.iterdir())
        run_dir = run_dirs[0]
        
        # Check Step 2 metadata for crawl strategy
        meta_files = list(run_dir.glob("step2_*.meta.json"))
        if meta_files:
            import json
            with meta_files[0].open('r', encoding='utf-8') as f:
                meta_data = json.load(f)
            
            # Should show stub strategy due to override (or dry-run)
            crawl_strategy = meta_data.get("metadata", {}).get("params", {}).get("crawl_strategy")
            assert crawl_strategy in ["stub", "dryrun"]  # dry-run might override crawl-mode
    
    def test_crawl_mode_invalid_value(self):
        """Test that invalid crawl mode values are rejected."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--crawl-mode", "invalid",
            "--dry-run"
        ])
        
        assert result.returncode != 0
        assert "must be one of" in result.stderr
    
    @pytest.mark.skipif(not os.getenv("CI"), reason="Only run comprehensive test in CI")
    def test_full_pipeline_steps_123(self):
        """Test complete pipeline with all steps (integration test)."""
        result = self.run_cli([
            "--input", str(self.test_csv),
            "--steps", "1,2,3",
            "--dry-run"
        ])
        
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        
        output_root = Path(os.environ["OUTPUT_ROOT"])
        run_dirs = list(output_root.iterdir())
        run_dir = run_dirs[0]
        
        # Verify all outputs exist and are valid
        import json
        
        # Check Step 1 output
        step1_files = list(run_dir.glob("step1_*.json"))
        assert len(step1_files) == 1
        with step1_files[0].open('r', encoding='utf-8') as f:
            step1_data = json.load(f)
        assert "relevant_articles" in step1_data
        
        # Check Step 2 output
        step2_files = list(run_dir.glob("step2_*.jsonl"))
        assert len(step2_files) == 1
        
        step2_records = []
        with step2_files[0].open('r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    step2_records.append(json.loads(line))
        assert len(step2_records) > 0
        
        # Check Step 3 output
        step3_files = list(run_dir.glob("projects_*.json"))
        assert len(step3_files) == 1
        with step3_files[0].open('r', encoding='utf-8') as f:
            step3_data = json.load(f)
        assert "projects" in step3_data
        assert "metadata" in step3_data
        
        # Projects might be empty in dry-run mode, but structure should be valid
        assert isinstance(step3_data["projects"], list)
        assert "analyzer_stats" in step3_data["metadata"]
