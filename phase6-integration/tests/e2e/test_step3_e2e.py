"""
End-to-end tests for Step 3 (project analysis) integration.

Tests the complete pipeline from Step 2 JSONL input to Step 3 project output.
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from src.phase6.writers.step_writers import write_step3
from src.phase6.utils.timezone import now_utc_iso


@pytest.mark.e2e
class TestStep3E2E:
    """End-to-end tests for Step 3 processing."""
    
    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.output_dir = Path(self.temp_dir) / "output"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_step3_empty_jsonl(self):
        """Test Step 3 with empty JSONL input."""
        # Create empty JSONL file
        jsonl_path = Path(self.temp_dir) / "empty_step2.jsonl"
        jsonl_path.write_text("", encoding="utf-8")
        
        # Run Step 3
        result_path = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_empty",
            paramhash6="abc123",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        # Verify output
        assert result_path.exists()
        with result_path.open('r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        assert "metadata" in result_data
        assert "projects" in result_data
        assert result_data["projects"] == []
        assert result_data["metadata"]["analyzer_stats"]["groups_formed"] == 0
        assert result_data["metadata"]["analyzer_stats"]["articles_grouped"] == 0
    
    def test_step3_single_project_jsonl(self):
        """Test Step 3 with single project JSONL input."""
        # Create Step 2 JSONL with one record
        jsonl_path = Path(self.temp_dir) / "single_step2.jsonl"
        step2_record = {
            "id": 1,
            "title": "Uniswap V4 Launch",
            "url": "https://uniswap.org/blog/v4-launch",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "official",
            "relevance_score": 9.0,
            "urgency": "high",
            "confidence": "high",
            "project_name": "Uniswap",
            "content_path": "data/content/ab/abcd1234.txt.gz",
            "text_length": 1000,
            "checksum_sha256": "abcd1234efgh5678",
            "crawl_method": "live",
            "crawl_success": True,
            "crawl_timestamp": "2024-01-01T10:05:00Z",
            "extraction_metadata": {"final_url": "https://uniswap.org/blog/v4-launch"}
        }
        
        with jsonl_path.open('w', encoding='utf-8') as f:
            f.write(json.dumps(step2_record, ensure_ascii=False) + "\n")
        
        # Run Step 3
        result_path = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_single",
            paramhash6="def456",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        # Verify output
        assert result_path.exists()
        with result_path.open('r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        assert len(result_data["projects"]) == 1
        
        project = result_data["projects"][0]
        assert project["name"] == "Uniswap"
        assert project["confidence_score"] == 0.9  # "high" -> 0.9
        assert project["id"].startswith("proj_")
        assert len(project["id"]) == 11  # "proj_" + 6 chars
        assert len(project["source_refs"]) == 1
        assert project["source_refs"][0]["article_id"] == 1
        
        # Verify metadata
        stats = result_data["metadata"]["analyzer_stats"]
        assert stats["groups_formed"] == 1
        assert stats["articles_grouped"] == 1
        assert stats["duration_seconds"] >= 0
    
    def test_step3_multiple_projects_jsonl(self):
        """Test Step 3 with multiple projects that should merge."""
        # Create Step 2 JSONL with records that should merge by domain
        jsonl_path = Path(self.temp_dir) / "multi_step2.jsonl"
        
        records = [
            {
                "id": 1,
                "title": "Uniswap V4 Launch",
                "url": "https://uniswap.org/blog/v4-launch",
                "publish_time": "2024-01-01T10:00:00Z",
                "source": "official",
                "relevance_score": 9.0,
                "urgency": "high",
                "confidence": "high",
                "project_name": "Uniswap",
                "content_path": "data/content/ab/abcd1234.txt.gz",
                "text_length": 1000,
                "checksum_sha256": "abcd1234efgh5678",
                "crawl_method": "live",
                "crawl_success": True,
                "crawl_timestamp": "2024-01-01T10:05:00Z",
                "extraction_metadata": {}
            },
            {
                "id": 2,
                "title": "Uniswap New Features",
                "url": "https://blog.uniswap.org/new-features",
                "publish_time": "2024-01-01T11:00:00Z",
                "source": "official",
                "relevance_score": 8.0,
                "urgency": "medium",
                "confidence": "medium",
                "project_name": "Uniswap Protocol",
                "content_path": "data/content/cd/cdef5678.txt.gz",
                "text_length": 800,
                "checksum_sha256": "cdef5678ijkl9012",
                "crawl_method": "live",
                "crawl_success": True,
                "crawl_timestamp": "2024-01-01T11:05:00Z",
                "extraction_metadata": {}
            },
            {
                "id": 3,
                "title": "Compound Updates",
                "url": "https://compound.finance/news",
                "publish_time": "2024-01-01T12:00:00Z",
                "source": "official",
                "relevance_score": 7.0,
                "urgency": "normal",
                "confidence": "medium",
                "project_name": "Compound",
                "content_path": "data/content/ef/efgh9012.txt.gz",
                "text_length": 600,
                "checksum_sha256": "efgh9012mnop3456",
                "crawl_method": "live",
                "crawl_success": True,
                "crawl_timestamp": "2024-01-01T12:05:00Z",
                "extraction_metadata": {}
            }
        ]
        
        with jsonl_path.open('w', encoding='utf-8') as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        
        # Run Step 3
        result_path = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_multi",
            paramhash6="ghi789",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        # Verify output
        assert result_path.exists()
        with result_path.open('r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        # Should have 2 projects (Uniswap records merged, Compound separate)
        assert len(result_data["projects"]) == 2
        
        # Find Uniswap project (should have merged)
        uniswap_project = None
        compound_project = None
        for project in result_data["projects"]:
            if "uniswap" in project["name"].lower():
                uniswap_project = project
            elif "compound" in project["name"].lower():
                compound_project = project
        
        assert uniswap_project is not None
        assert compound_project is not None
        
        # Verify Uniswap merging
        assert len(uniswap_project["source_refs"]) == 2  # Merged from 2 articles
        assert uniswap_project["confidence_score"] == 0.9  # Max of high, medium
        assert uniswap_project["analysis"]["articles_count"] == 2
        
        # Verify Compound standalone
        assert len(compound_project["source_refs"]) == 1
        assert compound_project["confidence_score"] == 0.6  # medium
        
        # Verify metadata
        stats = result_data["metadata"]["analyzer_stats"]
        assert stats["groups_formed"] == 2
        assert stats["articles_grouped"] == 3
        assert stats["merge_rules_hit"] == 1  # One group with >1 article
    
    def test_step3_stable_ids_across_runs(self):
        """Test that project IDs are stable across multiple runs."""
        # Create consistent Step 2 JSONL
        jsonl_path = Path(self.temp_dir) / "stable_step2.jsonl"
        step2_record = {
            "id": 1,
            "title": "Test Project",
            "url": "https://test.com/info",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Test Project",
            "content_path": "data/content/test.txt.gz",
            "text_length": 500,
            "checksum_sha256": "test1234",
            "crawl_method": "stub",
            "crawl_success": True,
            "crawl_timestamp": "2024-01-01T10:05:00Z",
            "extraction_metadata": {}
        }
        
        with jsonl_path.open('w', encoding='utf-8') as f:
            f.write(json.dumps(step2_record, ensure_ascii=False) + "\n")
        
        # Run Step 3 twice
        result_path1 = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_stable1",
            paramhash6="stable1",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        result_path2 = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_stable2",
            paramhash6="stable2",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        # Load both results
        with result_path1.open('r', encoding='utf-8') as f:
            result1 = json.load(f)
        with result_path2.open('r', encoding='utf-8') as f:
            result2 = json.load(f)
        
        # Verify same project ID despite different run IDs
        assert len(result1["projects"]) == 1
        assert len(result2["projects"]) == 1
        assert result1["projects"][0]["id"] == result2["projects"][0]["id"]
    
    def test_step3_non_jsonl_input(self):
        """Test Step 3 with non-JSONL input (should use empty placeholder)."""
        # Create non-JSONL file
        json_path = Path(self.temp_dir) / "step1_output.json"
        json_path.write_text('{"metadata": {}, "relevant_articles": []}', encoding="utf-8")
        
        # Run Step 3
        result_path = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_json",
            paramhash6="json123",
            schema_version="1.0.0",
            input_file=str(json_path)
        )
        
        # Verify output (should be empty placeholder)
        assert result_path.exists()
        with result_path.open('r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        assert result_data["projects"] == []
        assert result_data["metadata"]["analyzer_stats"]["groups_formed"] == 0
        assert result_data["metadata"]["analyzer_stats"]["articles_grouped"] == 0
    
    def test_step3_schema_compliance(self):
        """Test that Step 3 output matches expected schema structure."""
        # Create minimal JSONL
        jsonl_path = Path(self.temp_dir) / "schema_step2.jsonl"
        record = {
            "id": 1,
            "title": "Schema Test",
            "url": "https://schema.test/info",
            "publish_time": "2024-01-01T10:00:00Z",
            "source": "test",
            "relevance_score": 7.0,
            "urgency": "normal",
            "confidence": "medium",
            "project_name": "Schema Project",
            "content_path": "test.gz",
            "text_length": 100,
            "checksum_sha256": "schema123",
            "crawl_method": "stub",
            "crawl_success": True,
            "crawl_timestamp": "2024-01-01T10:05:00Z",
            "extraction_metadata": {}
        }
        
        with jsonl_path.open('w', encoding='utf-8') as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        
        # Run Step 3
        result_path = write_step3(
            out_dir=self.output_dir,
            run_id="test_run_schema",
            paramhash6="schema1",
            schema_version="1.0.0",
            input_file=str(jsonl_path)
        )
        
        # Verify schema compliance
        with result_path.open('r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        # Check top-level structure
        assert "metadata" in result_data
        assert "projects" in result_data
        
        # Check metadata structure
        metadata = result_data["metadata"]
        required_metadata_fields = ["schema_version", "producer", "generated_at", "run_id", "input_file", "params"]
        for field in required_metadata_fields:
            assert field in metadata, f"Missing required metadata field: {field}"
        
        # Check project structure (if any projects)
        if result_data["projects"]:
            project = result_data["projects"][0]
            required_project_fields = ["id", "name", "description", "confidence_score", "discovered_at"]
            for field in required_project_fields:
                assert field in project, f"Missing required project field: {field}"
            
            # Check types
            assert isinstance(project["confidence_score"], (int, float))
            assert 0 <= project["confidence_score"] <= 1
            assert isinstance(project["source_refs"], list)
            
            # Check source_refs structure
            if project["source_refs"]:
                source_ref = project["source_refs"][0]
                assert "article_id" in source_ref
                assert isinstance(source_ref["article_id"], int)
