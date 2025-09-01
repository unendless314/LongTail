"""
Integration tests for Luigi workflow orchestration.

Tests the idempotent execution, resumption, and force re-run capabilities
of the Luigi-based Phase 6 workflow system.
"""

import os
import json
import shutil
from pathlib import Path
from typing import List, Dict

import pytest
import luigi

from src.phase6.luigi.tasks import Step1Task, Step2Task, Step3Task, Phase6Pipeline
from src.phase6.luigi.path_resolver import create_path_resolver
from src.phase6.luigi.validation import create_file_validator
from src.phase6.core.hash_basis import build_hash_basis
from src.phase6.utils.timezone import now_utc_iso, compact_ts


@pytest.mark.integration
class TestLuigiIdempotent:
    """Test idempotent execution of Luigi tasks."""
    
    def test_step1_idempotent(self, tmp_output, example_csv, env_stub_crawl):
        """Test Step1 idempotent execution: first run creates output, second run skips."""
        # Create test CSV
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article 1", "publish_time": "2024-01-01T10:00:00Z"},
            {"url": "https://example.com/article2", "title": "Test Article 2", "publish_time": "2024-01-01T11:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        # Generate consistent run parameters
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        # Task parameters
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # First run - should execute
        task1 = Step1Task(**task_params)
        assert not task1.complete(), "Task should not be complete initially"
        
        result1 = luigi.build([task1], local_scheduler=True, no_lock=True)
        assert result1, "First Luigi build should succeed"
        assert task1.complete(), "Task should be complete after first run"
        
        # Verify output files exist
        path_resolver = create_path_resolver()
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        assert len(step1_files) > 0, "Step 1 output file should exist"
        assert step1_files[0].path.exists(), "Step 1 JSON file should exist"
        
        # Verify .done marker exists
        done_path = path_resolver.get_done_marker_path(run_id, paramhash6, '1.0.0', 'step1')
        assert done_path.exists(), ".done marker should exist"
        
        # Second run - should skip (idempotent)
        task2 = Step1Task(**task_params)
        assert task2.complete(), "Task should be complete without re-execution"
        
        # Track file modification time
        original_mtime = step1_files[0].path.stat().st_mtime
        
        result2 = luigi.build([task2], local_scheduler=True, no_lock=True)
        assert result2, "Second Luigi build should succeed (skip)"
        
        # File should not be modified
        current_mtime = step1_files[0].path.stat().st_mtime
        assert current_mtime == original_mtime, "Output file should not be modified on second run"
    
    def test_step2_resume_after_partial_failure(self, tmp_output, example_csv, env_stub_crawl):
        """Test Step2 resume: delete meta.json, should only redo Step2, not Step1."""
        # Create test CSV
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article 1", "publish_time": "2024-01-01T10:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        # Generate consistent parameters
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # First complete run: Step1 → Step2
        pipeline_task = Step2Task(**task_params)  # This depends on Step1Task
        result1 = luigi.build([pipeline_task], local_scheduler=True, no_lock=True)
        assert result1, "Initial pipeline should succeed"
        
        path_resolver = create_path_resolver()
        
        # Verify both Step1 and Step2 completed
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        jsonl_files, meta_files = path_resolver.get_step2_files(run_id, paramhash6, '1.0.0')
        
        assert len(step1_files) > 0, "Step1 should have output"
        assert len(jsonl_files) > 0, "Step2 JSONL should exist"
        assert len(meta_files) > 0, "Step2 meta should exist"
        
        step1_mtime = step1_files[0].path.stat().st_mtime
        jsonl_mtime = jsonl_files[0].path.stat().st_mtime
        
        # Simulate partial failure by deleting Step2 meta file and .done marker
        meta_files[0].path.unlink()
        step2_done_path = path_resolver.get_done_marker_path(run_id, paramhash6, '1.0.0', 'step2')
        if step2_done_path.exists():
            step2_done_path.unlink()
        
        # Resume run - should only redo Step2
        resume_task = Step2Task(**task_params)
        assert not resume_task.complete(), "Step2 should not be complete after meta deletion"
        
        result2 = luigi.build([resume_task], local_scheduler=True, no_lock=True)
        assert result2, "Resume build should succeed"
        
        # Verify Step1 was not re-executed (file not modified)
        current_step1_mtime = step1_files[0].path.stat().st_mtime
        assert current_step1_mtime == step1_mtime, "Step1 output should not be modified during resume"
        
        # Verify Step2 was re-executed
        updated_jsonl_files, updated_meta_files = path_resolver.get_step2_files(run_id, paramhash6, '1.0.0')
        assert len(updated_meta_files) > 0, "Step2 meta should be recreated"
        assert updated_meta_files[0].path.exists(), "New meta file should exist"
    
    def test_force_rerun_all_steps(self, tmp_output, example_csv, env_stub_crawl):
        """Test --force flag: regenerate all outputs even if they exist."""
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article 1", "publish_time": "2024-01-01T10:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        base_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # First run without force
        normal_params = {**base_params, 'force': False}
        task1 = Step1Task(**normal_params)
        result1 = luigi.build([task1], local_scheduler=True, no_lock=True)
        assert result1, "Initial run should succeed"
        
        path_resolver = create_path_resolver()
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        original_mtime = step1_files[0].path.stat().st_mtime
        
        # Second run with force=True - should re-execute
        force_params = {**base_params, 'force': True}
        task2 = Step1Task(**force_params)
        assert not task2.complete(), "Task should not be complete when force=True"
        
        result2 = luigi.build([task2], local_scheduler=True, no_lock=True)
        assert result2, "Forced run should succeed"
        
        # Verify file was regenerated
        updated_step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        current_mtime = updated_step1_files[0].path.stat().st_mtime
        assert current_mtime != original_mtime, "Output should be regenerated with --force"
    
    def test_complete_pipeline_chain(self, tmp_output, example_csv, env_stub_crawl):
        """Test complete Step1→Step2→Step3 pipeline execution with dependency resolution."""
        test_data = [
            {"url": "https://example.com/crypto1", "title": "New DeFi Protocol Launch", "publish_time": "2024-01-01T10:00:00Z"},
            {"url": "https://example.com/crypto2", "title": "Bitcoin Price Analysis", "publish_time": "2024-01-01T11:00:00Z"},
        ]
        csv_path = example_csv(test_data)
        
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',  # Use stub mode for fast testing
            'concurrency': 1
        }
        
        # Run complete pipeline
        pipeline_task = Phase6Pipeline(**task_params)
        result = luigi.build([pipeline_task], local_scheduler=True, no_lock=True)
        assert result, "Complete pipeline should succeed"
        
        # Verify all outputs exist
        path_resolver = create_path_resolver()
        file_validator = create_file_validator()
        
        # Check Step1 outputs
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        assert len(step1_files) > 0, "Step1 output should exist"
        step1_validation = file_validator.validate_file(step1_files[0].path, 'step1', strict=True)
        assert step1_validation.valid, f"Step1 output should be valid: {step1_validation.errors}"
        
        # Check Step2 outputs
        jsonl_files, meta_files = path_resolver.get_step2_files(run_id, paramhash6, '1.0.0')
        assert len(jsonl_files) > 0, "Step2 JSONL should exist"
        assert len(meta_files) > 0, "Step2 meta should exist"
        
        jsonl_validation = file_validator.validate_file(jsonl_files[0].path, 'step2_jsonl', strict=True)
        assert jsonl_validation.valid, f"Step2 JSONL should be valid: {jsonl_validation.errors}"
        
        meta_validation = file_validator.validate_file(meta_files[0].path, 'step2_meta', strict=True)
        assert meta_validation.valid, f"Step2 meta should be valid: {meta_validation.errors}"
        
        # Check Step3 outputs
        step3_files = path_resolver.get_step3_files(run_id, paramhash6, '1.0.0')
        assert len(step3_files) > 0, "Step3 output should exist"
        step3_validation = file_validator.validate_file(step3_files[0].path, 'step3', strict=True)
        assert step3_validation.valid, f"Step3 output should be valid: {step3_validation.errors}"
        
        # Verify all .done markers exist
        for step in ['step1', 'step2', 'step3']:
            done_path = path_resolver.get_done_marker_path(run_id, paramhash6, '1.0.0', step)
            assert done_path.exists(), f".done marker for {step} should exist"
            
            # Validate .done marker content
            with done_path.open('r', encoding='utf-8') as f:
                done_data = json.load(f)
            assert 'completed_at' in done_data, f"{step} .done marker should have completion timestamp"
            assert 'files' in done_data, f"{step} .done marker should list output files"
            assert 'validation_results' in done_data, f"{step} .done marker should have validation results"
        
        # Second run should be completely skipped (idempotent)
        pipeline_task2 = Phase6Pipeline(**task_params)
        assert pipeline_task2.complete(), "Pipeline should be complete without re-execution"
        
        result2 = luigi.build([pipeline_task2], local_scheduler=True, no_lock=True)
        assert result2, "Second pipeline run should succeed (all skipped)"


@pytest.mark.integration
class TestLuigiValidation:
    """Test Luigi workflow validation and error handling."""
    
    def test_strict_validation_success(self, tmp_output, example_csv, env_stub_crawl):
        """Test behavior when strict validation passes correctly."""
        # Create test CSV
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article", "publish_time": "2024-01-01T10:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        # Task with strict validation enabled
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': True,  # Enable strict mode
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # Run should succeed even with zero results (which is valid in stub mode)
        task = Step1Task(**task_params)
        result = luigi.build([task], local_scheduler=True, no_lock=True)
        assert result, "Luigi build should succeed with strict validation in stub mode"
        
        # .done marker should be created on success
        path_resolver = create_path_resolver()
        done_path = path_resolver.get_done_marker_path(run_id, paramhash6, '1.0.0', 'step1')
        assert done_path.exists(), ".done marker should exist after successful validation"
        
        # Verify the output file follows correct schema
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        assert len(step1_files) > 0, "Step 1 output should exist"
        
        # Validate the schema directly
        import json
        from src.phase6.luigi.schema import SchemaValidator
        
        with step1_files[0].path.open() as f:
            data = json.load(f)
        
        validator = SchemaValidator()
        result = validator.validate_step1_schema(data, strict=True)
        assert result.valid, f"Output should pass strict schema validation: {result.errors}"
    
    def test_non_strict_validation_warning(self, tmp_output, example_csv, env_stub_crawl, monkeypatch):
        """Test behavior when non-strict validation issues warnings but continues."""
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article", "publish_time": "2024-01-01T10:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': False,  # Disable strict mode
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # Mock schema validation to return warnings
        def mock_validate_step1(self, data, strict=True):
            from src.phase6.luigi.validation import ValidationResult
            if strict:
                return ValidationResult(valid=False, errors=["Validation issue"])
            else:
                return ValidationResult(valid=True, errors=["Warning: Validation issue"])
        
        monkeypatch.setattr("src.phase6.luigi.validation.SchemaValidator.validate_step1_schema", mock_validate_step1)
        
        # Run should succeed despite validation warnings
        task = Step1Task(**task_params)
        result = luigi.build([task], local_scheduler=True, no_lock=True)
        assert result, "Luigi build should succeed with warnings in non-strict mode"
        
        # .done marker should be created
        path_resolver = create_path_resolver()
        done_path = path_resolver.get_done_marker_path(run_id, paramhash6, '1.0.0', 'step1')
        assert done_path.exists(), ".done marker should exist even with validation warnings"


@pytest.mark.integration
class TestLuigiErrorRecovery:
    """Test error scenarios and recovery mechanisms."""
    
    def test_missing_input_file(self, tmp_output, env_stub_crawl):
        """Test behavior when input file is missing."""
        hash_basis, paramhash6 = build_hash_basis(Path("/nonexistent.csv"), dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': '/nonexistent.csv',  # Non-existent file
            'force': False,
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        task = Step1Task(**task_params)
        
        # Should fail gracefully
        result = luigi.build([task], local_scheduler=True, no_lock=True)
        assert not result, "Luigi build should fail with missing input file"
    
    def test_dependency_missing(self, tmp_output, example_csv, env_stub_crawl):
        """Test Step2 behavior when Step1 dependency is missing."""
        test_data = [
            {"url": "https://example.com/article1", "title": "Test Article", "publish_time": "2024-01-01T10:00:00Z"}
        ]
        csv_path = example_csv(test_data)
        
        hash_basis, paramhash6 = build_hash_basis(csv_path, dry_run=True)
        run_id = f"{compact_ts(now_utc_iso())}-{paramhash6}"
        
        task_params = {
            'run_id': run_id,
            'paramhash6': paramhash6,
            'schema_version': '1.0.0',
            'input_file': str(csv_path),
            'force': False,
            'strict_validation': True,
            'processing_mode': 'balanced',
            'crawl_mode': 'stub',
            'concurrency': 1
        }
        
        # Try to run Step2 directly without Step1
        step2_task = Step2Task(**task_params)
        
        # Luigi should automatically run Step1 as dependency
        result = luigi.build([step2_task], local_scheduler=True, no_lock=True)
        assert result, "Luigi should automatically resolve Step1 dependency"
        
        # Verify both Step1 and Step2 outputs exist
        path_resolver = create_path_resolver()
        step1_files = path_resolver.get_step1_files(run_id, paramhash6, '1.0.0')
        jsonl_files, meta_files = path_resolver.get_step2_files(run_id, paramhash6, '1.0.0')
        
        assert len(step1_files) > 0, "Step1 dependency should be resolved"
        assert len(jsonl_files) > 0, "Step2 JSONL should be created"
        assert len(meta_files) > 0, "Step2 meta should be created"