"""
Unit tests for src.phase6.core.hash_basis module.

Tests SHA computation, prompt version parsing, environment parameters, and paramhash6 generation.
"""
import pytest
import tempfile
import json
import os
from pathlib import Path
from unittest.mock import patch
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.core.hash_basis import (
    compute_file_sha256, read_prompt_version, build_hash_basis
)


class TestComputeFileSha256:
    """Test file SHA256 computation."""
    
    def test_compute_file_sha256(self):
        """Test SHA256 computation for a known file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test content")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            sha = compute_file_sha256(temp_path)
            # Known SHA256 for "test content"
            expected = "6ae8a75555209fd6c44157c0aed8016e763ff435a19cf186f76863140143ff72"
            assert sha == expected
        finally:
            temp_path.unlink()
    
    def test_compute_empty_file_sha256(self):
        """Test SHA256 computation for empty file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            temp_path = Path(f.name)
        
        try:
            sha = compute_file_sha256(temp_path)
            # Known SHA256 for empty file
            expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
            assert sha == expected
        finally:
            temp_path.unlink()


class TestReadPromptVersion:
    """Test prompt version parsing from template files."""
    
    def test_valid_prompt_header(self):
        """Test parsing valid prompt version from header."""
        content = """---
prompt_version: 2.1.0
description: Test prompt
---
This is the actual prompt content.
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".j2", delete=False) as f:
            f.write(content)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            version = read_prompt_version(temp_path)
            assert version == "2.1.0"
        finally:
            temp_path.unlink()
    
    def test_no_header_defaults_to_000(self):
        """Test files without header default to version 0.0.0."""
        content = "This is just prompt content without header."
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".j2", delete=False) as f:
            f.write(content)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            version = read_prompt_version(temp_path)
            assert version == "0.0.0"
        finally:
            temp_path.unlink()
    
    def test_incomplete_header_defaults_to_000(self):
        """Test incomplete headers default to version 0.0.0."""
        content = """---
description: Test prompt without version
---
Content here.
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".j2", delete=False) as f:
            f.write(content)
            f.flush()
            temp_path = Path(f.name)
        
        try:
            version = read_prompt_version(temp_path)
            assert version == "0.0.0"
        finally:
            temp_path.unlink()
    
    def test_nonexistent_file_defaults_to_000(self):
        """Test nonexistent files default to version 0.0.0."""
        nonexistent_path = Path("/nonexistent/file.j2")
        version = read_prompt_version(nonexistent_path)
        assert version == "0.0.0"


class TestBuildHashBasis:
    """Test hash basis building with parameters and environment."""
    
    def test_build_hash_basis_with_file(self):
        """Test hash basis building with existing input file."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test,data\n1,value")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            with patch.dict(os.environ, {
                "PROCESSING_MODE": "fast",
                "OPENAI_MODEL_STEP1": "gpt-4",
                "OPENAI_MODEL_STEP3": "gpt-4",
                "LAYER1_THRESHOLD": "8.5",
                "AGGREGATION_POLICY": "all_signals",
                "CONCURRENT_REQUESTS": "5",
                "CRAWL_TIMEOUT_S": "45",
                "MAX_CONTENT_LENGTH": "60000"
            }):
                hash_basis, paramhash6 = build_hash_basis(temp_path, dry_run=True)
            
            # Check all expected fields are present
            assert "input_file_sha256" in hash_basis
            assert hash_basis["input_file_sha256"] != ""  # Should have SHA for existing file
            assert hash_basis["processing_mode"] == "fast"
            assert hash_basis["openai_model_step1"] == "gpt-4"
            assert hash_basis["openai_model_step3"] == "gpt-4"
            assert hash_basis["relevance_threshold"] == 8.5
            assert hash_basis["dry_run"] is True
            assert hash_basis["aggregation_policy"] == "all_signals"
            assert hash_basis["concurrency"] == 5
            assert hash_basis["crawl_timeout_s"] == 45
            assert hash_basis["max_content_length"] == 60000
            
            # Check paramhash6 is 6 characters
            assert len(paramhash6) == 6
            assert paramhash6.isalnum()
            
        finally:
            temp_path.unlink()
    
    def test_build_hash_basis_defaults(self):
        """Test hash basis building with default environment values."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            # Clear environment to test defaults
            with patch.dict(os.environ, {}, clear=True):
                hash_basis, paramhash6 = build_hash_basis(temp_path, dry_run=False)
            
            # Check defaults
            assert hash_basis["processing_mode"] == "balanced"
            assert hash_basis["openai_model_step1"] == "gpt-5-mini"
            assert hash_basis["openai_model_step3"] == "gpt-5-mini"
            assert hash_basis["relevance_threshold"] == 7.0
            assert hash_basis["dry_run"] is False
            assert hash_basis["aggregation_policy"] == "strong_only"
            assert hash_basis["concurrency"] == 3
            assert hash_basis["crawl_timeout_s"] == 30
            assert hash_basis["max_content_length"] == 50000
            
        finally:
            temp_path.unlink()
    
    def test_nonexistent_file_empty_sha(self):
        """Test hash basis building with nonexistent input file."""
        nonexistent_path = Path("/nonexistent/file.csv")
        
        hash_basis, paramhash6 = build_hash_basis(nonexistent_path, dry_run=True)
        
        assert hash_basis["input_file_sha256"] == ""
        assert len(paramhash6) == 6
    
    def test_paramhash6_changes_with_content(self):
        """Test paramhash6 changes when parameters change."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            # First hash basis
            _, hash1 = build_hash_basis(temp_path, dry_run=True)
            
            # Second hash basis with different threshold
            with patch.dict(os.environ, {"LAYER1_THRESHOLD": "8.0"}):
                _, hash2 = build_hash_basis(temp_path, dry_run=True)
            
            # Hashes should be different
            assert hash1 != hash2
            assert len(hash1) == 6
            assert len(hash2) == 6
            
        finally:
            temp_path.unlink()
    
    def test_prompt_version_integration(self):
        """Test prompt version is included in hash basis."""
        # Create temporary prompt file
        prompt_content = """---
prompt_version: 3.2.1
---
Test prompt content
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".j2", delete=False) as f:
            f.write(prompt_content)
            f.flush()
            prompt_path = Path(f.name)
        
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test")
            f.flush()
            input_path = Path(f.name)
        
        try:
            with patch.dict(os.environ, {
                "PROMPTS_DIR": str(prompt_path.parent),
                "PROMPT_STEP1_TEMPLATE": prompt_path.name,
                "PROMPT_STEP3_TEMPLATE": prompt_path.name
            }):
                hash_basis, _ = build_hash_basis(input_path, dry_run=True)
            
            assert hash_basis["prompt_step1_version"] == "3.2.1"
            assert hash_basis["prompt_step3_version"] == "3.2.1"
            
        finally:
            prompt_path.unlink()
            input_path.unlink()
    
    def test_invalid_numeric_env_vars_fallback(self):
        """Test invalid numeric environment variables fall back to defaults."""
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
            f.write("test")
            f.flush()
            temp_path = Path(f.name)
        
        try:
            with patch.dict(os.environ, {
                "LAYER1_THRESHOLD": "invalid",
                "CONCURRENT_REQUESTS": "not_a_number",
                "CRAWL_TIMEOUT_S": "bad_value",
                "MAX_CONTENT_LENGTH": "also_bad"
            }):
                hash_basis, _ = build_hash_basis(temp_path, dry_run=True)
            
            # Should fall back to defaults
            assert hash_basis["relevance_threshold"] == 7.0
            assert hash_basis["concurrency"] == 3
            assert hash_basis["crawl_timeout_s"] == 30
            assert hash_basis["max_content_length"] == 50000
            
        finally:
            temp_path.unlink()
