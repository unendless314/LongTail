"""
Tests for JSON schema validation functionality.

Tests schema compliance of Phase 6 outputs and validation tool functionality.
"""

import json
import tempfile
import pytest
from pathlib import Path
from tools.validate_jsonl import SchemaValidator, ValidationResult


class TestSchemaValidation:
    """Test suite for schema validation."""
    
    def setup_method(self):
        """Set up test environment."""
        self.schema_dir = Path("docs/api")
        self.examples_dir = Path("data/output/examples")
        self.validator = SchemaValidator(self.schema_dir)
    
    def test_validator_initialization(self):
        """Test that validator loads all schemas correctly."""
        expected_schemas = {"STEP1_TITLE_FILTER", "STEP2_CONTENT_CRAWL", "STEP2_META", "STEP3_PROJECTS"}
        assert set(self.validator.schemas.keys()) >= expected_schemas
        assert set(self.validator.validators.keys()) >= expected_schemas
    
    def test_schema_detection(self):
        """Test automatic schema detection from filenames."""
        test_cases = [
            ("step1.json", "STEP1_TITLE_FILTER"),
            ("step1_20240101_abc123_v1.0.0.json", "STEP1_TITLE_FILTER"),
            ("step2.jsonl", "STEP2_CONTENT_CRAWL"),
            ("step2_20240101_def456_v1.0.0.jsonl", "STEP2_CONTENT_CRAWL"),
            ("step2.meta.json", "STEP2_META"),
            ("step2_20240101_def456_v1.0.0.meta.json", "STEP2_META"),
            ("step3.json", "STEP3_PROJECTS"),
            ("projects_20240101_ghi789_v1.0.0.json", "STEP3_PROJECTS"),
            ("unknown.json", None)
        ]
        
        for filename, expected_schema in test_cases:
            detected = self.validator._detect_schema(Path(filename))
            assert detected == expected_schema, f"Failed for {filename}: got {detected}, expected {expected_schema}"
    
    @pytest.mark.skipif(not Path("data/output/examples/step1.json").exists(), 
                       reason="Example files not found")
    def test_step1_example_validation(self):
        """Test Step 1 example file validation."""
        step1_path = self.examples_dir / "step1.json"
        result = self.validator.validate_file(step1_path)
        
        assert isinstance(result, ValidationResult)
        assert result.success, f"Step 1 validation failed: {result.errors}"
        assert result.schema_name == "STEP1_TITLE_FILTER"
        assert result.total_records == 1
        assert result.valid_records == 1
    
    @pytest.mark.skipif(not Path("data/output/examples/step2.jsonl").exists(),
                       reason="Example files not found")
    def test_step2_jsonl_example_validation(self):
        """Test Step 2 JSONL example file validation."""
        step2_path = self.examples_dir / "step2.jsonl"
        result = self.validator.validate_file(step2_path)
        
        assert isinstance(result, ValidationResult)
        assert result.success, f"Step 2 JSONL validation failed: {result.errors}"
        assert result.schema_name == "STEP2_CONTENT_CRAWL"
        assert result.total_records > 0
        assert result.valid_records == result.total_records
    
    @pytest.mark.skipif(not Path("data/output/examples/step2.meta.json").exists(),
                       reason="Example files not found")
    def test_step2_meta_example_validation(self):
        """Test Step 2 meta file validation."""
        step2_meta_path = self.examples_dir / "step2.meta.json"
        result = self.validator.validate_file(step2_meta_path)
        
        assert isinstance(result, ValidationResult)
        assert result.success, f"Step 2 meta validation failed: {result.errors}"
        assert result.schema_name == "STEP2_META"
        assert result.total_records == 1
        assert result.valid_records == 1
    
    @pytest.mark.skipif(not Path("data/output/examples/step3.json").exists(),
                       reason="Example files not found")
    def test_step3_example_validation(self):
        """Test Step 3 example file validation."""
        step3_path = self.examples_dir / "step3.json"
        result = self.validator.validate_file(step3_path)
        
        assert isinstance(result, ValidationResult)
        assert result.success, f"Step 3 validation failed: {result.errors}"
        assert result.schema_name == "STEP3_PROJECTS"
        assert result.total_records == 1
        assert result.valid_records == 1
    
    def test_step1_schema_structure(self):
        """Test Step 1 schema has required structure."""
        schema = self.validator.schemas["STEP1_TITLE_FILTER"]
        
        assert schema["type"] == "object"
        assert "metadata" in schema["properties"]
        assert "relevant_articles" in schema["properties"]
        
        # Check metadata structure
        metadata_props = schema["properties"]["metadata"]["properties"]
        required_fields = ["schema_version", "producer", "generated_at", "run_id", "input_file", "params"]
        for field in required_fields:
            assert field in metadata_props
    
    def test_step2_meta_schema_structure(self):
        """Test Step 2 Meta schema has required structure."""
        schema = self.validator.schemas["STEP2_META"]
        
        assert schema["type"] == "object"
        required_top_level = ["metadata", "processing_stats", "idempotency_stats"]
        for field in required_top_level:
            assert field in schema["properties"]
            assert field in schema["required"]
        
        # Check processing_stats structure
        processing_stats = schema["properties"]["processing_stats"]["properties"]
        required_stats = ["total_processed", "successful_crawls", "failed_crawls", "success_rate"]
        for field in required_stats:
            assert field in processing_stats
        
        # Check idempotency_stats structure
        idempotency_stats = schema["properties"]["idempotency_stats"]["properties"]
        required_idempotency = ["reused_records", "new_fetches", "force_recrawl", "reuse_rate"]
        for field in required_idempotency:
            assert field in idempotency_stats
    
    def test_step3_schema_with_analyzer_stats(self):
        """Test Step 3 schema includes analyzer_stats."""
        schema = self.validator.schemas["STEP3_PROJECTS"]
        
        metadata_props = schema["properties"]["metadata"]["properties"]
        assert "analyzer_stats" in metadata_props
        
        analyzer_stats = metadata_props["analyzer_stats"]["properties"]
        required_analyzer = ["groups_formed", "articles_grouped", "merge_rules_hit", "duration_seconds"]
        for field in required_analyzer:
            assert field in analyzer_stats
    
    def test_step2_jsonl_extraction_metadata(self):
        """Test Step 2 JSONL schema includes all extraction_metadata fields."""
        schema = self.validator.schemas["STEP2_CONTENT_CRAWL"]
        
        # Get the crawled_articles.items schema
        items_schema = schema["properties"]["crawled_articles"]["items"]
        extraction_metadata = items_schema["properties"]["extraction_metadata"]["properties"]
        
        # Check for new fields added in Priority 1
        expected_fields = [
            "final_url", "status_code", "robots_allowed",
            "duration_ms", "bytes_downloaded", "error_message", 
            "fetch_status", "idempotency"
        ]
        for field in expected_fields:
            assert field in extraction_metadata, f"Missing extraction_metadata field: {field}"
        
        # Check idempotency nested structure
        idempotency_props = extraction_metadata["idempotency"]["properties"]
        idempotency_fields = ["reused_from_run_id", "original_crawl_timestamp", "original_crawl_method"]
        for field in idempotency_fields:
            assert field in idempotency_props
    
    def test_invalid_json_handling(self):
        """Test validation of invalid JSON."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('{"invalid": json}')  # Invalid JSON
            f.flush()
            
            temp_path = Path(f.name)
        
        try:
            result = self.validator.validate_file(temp_path, "STEP1_TITLE_FILTER")
            assert not result.success
            assert result.error_count > 0
        finally:
            temp_path.unlink()
    
    def test_schema_violation_detection(self):
        """Test detection of schema violations."""
        # Create Step 1 JSON with missing required field
        invalid_step1 = {
            "metadata": {
                "schema_version": "1.0.0",
                # Missing "producer" field
                "generated_at": "2024-01-01T10:00:00Z",
                "run_id": "test",
                "input_file": "test.csv",
                "params": {}
            },
            "relevant_articles": []
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(invalid_step1, f)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            result = self.validator.validate_file(temp_path, "STEP1_TITLE_FILTER")
            assert not result.success
            assert result.error_count > 0
            # Should have error about missing "producer" field
            assert any("producer" in str(error) for error in result.errors)
        finally:
            temp_path.unlink()
    
    def test_strict_mode_timestamp_validation(self):
        """Test strict mode validates Z-suffixed timestamps."""
        step1_no_z = {
            "metadata": {
                "schema_version": "1.0.0",
                "producer": "test",
                "generated_at": "2024-01-01T10:00:00",  # Missing Z suffix
                "run_id": "test",
                "input_file": "test.csv",
                "params": {}
            },
            "relevant_articles": []
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(step1_no_z, f)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            # Should pass basic validation
            result_basic = self.validator.validate_file(temp_path, "STEP1_TITLE_FILTER", strict=False)
            assert result_basic.success
            
            # Should fail strict validation
            result_strict = self.validator.validate_file(temp_path, "STEP1_TITLE_FILTER", strict=True)
            assert not result_strict.success
            assert any("should end with 'Z'" in str(error) for error in result_strict.errors)
        finally:
            temp_path.unlink()
    
    def test_step2_jsonl_line_by_line_validation(self):
        """Test JSONL validation processes each line separately."""
        # Create JSONL with one valid and one invalid record
        valid_record = {
            "id": 1, "title": "Valid", "url": "https://example.com", 
            "publish_time": "2024-01-01T10:00:00Z", "source": "test",
            "relevance_score": 7.0, "urgency": "normal", "confidence": "medium",
            "content_path": "test.gz", "text_length": 100, 
            "checksum_sha256": "a" * 64, "crawl_method": "test",
            "crawl_success": True, "crawl_timestamp": "2024-01-01T10:00:00Z",
            "extraction_metadata": {"final_url": "https://example.com", "status_code": 200, "robots_allowed": True}
        }
        
        invalid_record = {
            "id": "invalid_id",  # Should be integer
            "title": "Invalid", 
            # Missing required fields
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            f.write(json.dumps(valid_record) + "\n")
            f.write(json.dumps(invalid_record) + "\n")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            result = self.validator.validate_file(temp_path, "STEP2_CONTENT_CRAWL")
            assert result.total_records == 2
            assert result.valid_records == 1  # Only first record is valid
            assert result.error_count > 0
            # Should have line number in error
            assert any(error.get("line") == 2 for error in result.errors)
        finally:
            temp_path.unlink()
    
    def test_confidence_score_bounds_validation(self):
        """Test that confidence_score is validated to be between 0 and 1."""
        project_invalid_confidence = {
            "metadata": {
                "schema_version": "1.0.0",
                "producer": "test",
                "generated_at": "2024-01-01T10:00:00Z",
                "run_id": "test",
                "input_file": "test.jsonl",
                "params": {},
                "analyzer_stats": {
                    "groups_formed": 1,
                    "articles_grouped": 1,
                    "merge_rules_hit": 0,
                    "duration_seconds": 1.0
                }
            },
            "projects": [{
                "id": "proj_123456",
                "name": "Test Project",
                "description": "Test description",
                "confidence_score": 1.5,  # Invalid: > 1.0
                "discovered_at": "2024-01-01T10:00:00Z",
                "source_refs": []
            }]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(project_invalid_confidence, f)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            result = self.validator.validate_file(temp_path, "STEP3_PROJECTS")
            assert not result.success
            assert result.error_count > 0
            # Should have error about confidence_score bounds
            assert any("1.5 is greater than the maximum of 1" in str(error) for error in result.errors)
        finally:
            temp_path.unlink()


class TestValidationToolCLI:
    """Test the validation tool CLI functionality."""
    
    @pytest.mark.skipif(not Path("data/output/examples").exists(),
                       reason="Example files not found")
    def test_cli_directory_validation(self):
        """Test CLI validation of entire directory."""
        import subprocess
        import sys
        
        result = subprocess.run([
            sys.executable, "tools/validate_jsonl.py", 
            "--input-dir", "data/output/examples"
        ], capture_output=True, text=True, cwd=Path.cwd())
        
        assert result.returncode == 0, f"CLI validation failed: {result.stderr}"
        assert "🎉 All validations passed!" in result.stdout
        assert "Files processed: 4" in result.stdout
    
    @pytest.mark.skipif(not Path("data/output/examples/step1.json").exists(),
                       reason="Example files not found")  
    def test_cli_single_file_validation(self):
        """Test CLI validation of single file."""
        import subprocess
        import sys
        
        result = subprocess.run([
            sys.executable, "tools/validate_jsonl.py",
            "--input", "data/output/examples/step1.json"
        ], capture_output=True, text=True, cwd=Path.cwd())
        
        assert result.returncode == 0, f"CLI validation failed: {result.stderr}"
        assert "✅ PASS" in result.stdout
        assert "🎉 All validations passed!" in result.stdout
