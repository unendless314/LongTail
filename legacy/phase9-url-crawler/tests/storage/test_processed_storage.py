"""
Tests for storage.processed_storage - filename rules, dirs, validation

Tests ProcessedStorage class functionality including:
- Constructor validation with enable_validation flag
- Filename generation with _processed suffix
- Content validation (JSON/Markdown detection)
- Mirrors RawStorage behavior for collision handling
- Error mapping and exception handling
"""

import json
import logging
import os
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

import sys
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.storage.processed_storage import ProcessedStorage
from src.errors import FileSystemError, ErrorType


class TestProcessedStorageConstructor:
    """Test ProcessedStorage constructor and initialization"""
    
    @pytest.mark.unit
    def test_constructor_with_valid_directory(self, tmp_path):
        """Test constructor creates ProcessedStorage with valid directory"""
        storage_dir = tmp_path / "processed"
        
        storage = ProcessedStorage(str(storage_dir))
        
        assert storage.output_dir == storage_dir
        assert storage.collision_strategy == 'overwrite'
        assert storage.enable_validation == False  # Default off
        assert storage_dir.exists()
    
    @pytest.mark.unit
    def test_constructor_with_validation_enabled(self, tmp_path):
        """Test constructor with validation enabled"""
        storage_dir = tmp_path / "processed"
        
        storage = ProcessedStorage(
            str(storage_dir), 
            collision_strategy='increment',
            enable_validation=True
        )
        
        assert storage.enable_validation == True
        assert storage.collision_strategy == 'increment'
    
    @pytest.mark.unit
    def test_constructor_creates_parent_directories(self, tmp_path):
        """Test constructor creates parent directories if they don't exist"""
        deep_dir = tmp_path / "level1" / "level2" / "processed"
        
        storage = ProcessedStorage(str(deep_dir))
        
        assert deep_dir.exists()
        assert storage.output_dir == deep_dir
    
    @pytest.mark.unit
    @patch('os.access', return_value=False)
    def test_constructor_permission_error(self, mock_access, tmp_path):
        """Test constructor raises FileSystemError for permission issues"""
        storage_dir = tmp_path / "processed"
        storage_dir.mkdir(parents=True)
        
        with pytest.raises(FileSystemError) as exc_info:
            ProcessedStorage(str(storage_dir))
        
        assert exc_info.value.error_type == ErrorType.FILE_PERMISSION_ERROR
        assert "not writable" in str(exc_info.value)


class TestProcessedStorageValidation:
    """Test input validation methods (mirrors RawStorage)"""
    
    @pytest.mark.unit
    def test_validate_inputs_success(self, tmp_path):
        """Test _validate_inputs with valid inputs"""
        storage = ProcessedStorage(str(tmp_path))
        
        # Should not raise exception
        storage._validate_inputs(123, "Valid content", "Title", "Project")
    
    @pytest.mark.unit
    def test_validate_inputs_invalid_article_id(self, tmp_path):
        """Test _validate_inputs with invalid article_id"""
        storage = ProcessedStorage(str(tmp_path))
        
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(-1, "Content", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
    
    @pytest.mark.unit
    def test_validate_inputs_invalid_content(self, tmp_path):
        """Test _validate_inputs with invalid content"""
        storage = ProcessedStorage(str(tmp_path))
        
        # Empty content
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, "", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR


class TestProcessedStorageContentValidation:
    """Test content format validation functionality"""
    
    @pytest.mark.unit
    def test_validate_content_format_disabled_by_default(self, tmp_path):
        """Test that validation is disabled by default"""
        storage = ProcessedStorage(str(tmp_path), enable_validation=False)
        
        # Should not raise or log warnings when disabled
        storage._validate_content_format("invalid json content")
        storage._validate_content_format("")
        storage._validate_content_format("random text")
    
    @pytest.mark.unit
    def test_validate_content_format_json_valid(self, tmp_path, caplog):
        """Test validation recognizes valid JSON"""
        storage = ProcessedStorage(str(tmp_path), enable_validation=True)
        
        json_content = '{"project": "Test", "summary": "Valid JSON"}'
        
        # Set log level to capture DEBUG messages
        with caplog.at_level(logging.DEBUG):
            storage._validate_content_format(json_content)
        
        # Should log success for valid JSON
        assert "valid JSON" in caplog.text
    
    @pytest.mark.unit  
    def test_validate_content_format_markdown_detection(self, tmp_path, caplog):
        """Test validation recognizes Markdown format"""
        storage = ProcessedStorage(str(tmp_path), enable_validation=True)
        
        markdown_content = "# Main Title\n\n## Subtitle\n\nSome content here."
        
        # Set log level to capture DEBUG messages
        with caplog.at_level(logging.DEBUG):
            storage._validate_content_format(markdown_content)
        
        # Should log success for Markdown
        assert "Markdown format" in caplog.text
    
    @pytest.mark.unit
    def test_validate_content_format_warnings(self, tmp_path, caplog):
        """Test validation warns for unclear format"""
        storage = ProcessedStorage(str(tmp_path), enable_validation=True)
        
        # Test unclear format
        unclear_content = "Just some random text without clear structure"
        storage._validate_content_format(unclear_content)
        assert "format validation" in caplog.text
        
        # Test short content
        short_content = "Too short"
        storage._validate_content_format(short_content)
        assert "seems short" in caplog.text


class TestProcessedStorageFileOperations:
    """Test core file operations of ProcessedStorage"""
    
    @pytest.mark.unit
    def test_save_processed_file_success(self, tmp_path):
        """Test save_processed_file successfully saves file with _processed suffix"""
        storage = ProcessedStorage(str(tmp_path))
        content = '{"project": "TestProject", "summary": "Test content"}'
        
        result_path = storage.save_processed_file(123, content, "Test Title", "TestProject")
        
        # Verify file was created
        result_file = Path(result_path)
        assert result_file.exists()
        assert result_file.is_file()
        
        # Verify filename format with _processed suffix
        assert result_file.name == "123_testproject_test-title_processed.md"
        
        # Verify content
        with result_file.open('r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content
    
    @pytest.mark.unit
    def test_save_processed_file_mirrors_raw_storage_behavior(self, tmp_path):
        """Test that ProcessedStorage mirrors RawStorage filename sanitization"""
        storage = ProcessedStorage(str(tmp_path))
        content = "Processed content"
        
        # Test same cases as RawStorage but with _processed suffix
        test_cases = [
            ("Title with spaces!", "title-with-spaces"),
            ("Title/with\\slashes", "titlewithslashes"), 
            ("中文標題", "中文標題"),  # Unicode preservation
            ("", "untitled"),  # Empty title
        ]
        
        for title, expected_part in test_cases:
            result_path = storage.save_processed_file(123, content, title, "project")
            filename = Path(result_path).name
            # Should contain expected part AND _processed suffix
            assert expected_part in filename
            assert "_processed.md" in filename
    
    @pytest.mark.unit
    def test_save_processed_file_collision_strategies(self, tmp_path):
        """Test all collision strategies work the same as RawStorage"""
        
        # Test overwrite strategy (default)
        storage_overwrite = ProcessedStorage(str(tmp_path / "overwrite"), collision_strategy='overwrite')
        content1 = '{"version": 1}'
        content2 = '{"version": 2}'
        
        path1 = storage_overwrite.save_processed_file(123, content1, "test", "project")
        path2 = storage_overwrite.save_processed_file(123, content2, "test", "project")
        
        assert path1 == path2
        with Path(path2).open('r', encoding='utf-8') as f:
            final_content = f.read()
        assert final_content == content2
        
        # Test increment strategy
        storage_increment = ProcessedStorage(str(tmp_path / "increment"), collision_strategy='increment')
        
        paths = []
        for i in range(3):
            content = f'{{"iteration": {i + 1}}}'
            path = storage_increment.save_processed_file(456, content, "test", "project")
            paths.append(path)
        
        # Should create different files
        assert len(set(paths)) == 3
        
        filenames = [Path(p).name for p in paths]
        assert "456_project_test_processed.md" in filenames
        assert "456_project_test_processed_1.md" in filenames
        assert "456_project_test_processed_2.md" in filenames
    
    @pytest.mark.unit
    def test_save_processed_file_with_validation_enabled(self, tmp_path, caplog):
        """Test save_processed_file with content validation enabled"""
        storage = ProcessedStorage(str(tmp_path), enable_validation=True)
        
        # Test with valid JSON
        json_content = '{"project": "ValidProject", "status": "completed"}'
        
        # Set log level to capture DEBUG messages
        with caplog.at_level(logging.DEBUG):
            result_path = storage.save_processed_file(789, json_content, "JSON Test", "Validation")
        
        # File should be saved regardless of validation result
        assert Path(result_path).exists()
        
        # Should log validation success
        assert "valid JSON" in caplog.text
        
        # Test with Markdown content
        caplog.clear()
        markdown_content = "# Project Report\n\n## Summary\n\nAll good."
        
        with caplog.at_level(logging.DEBUG):
            result_path2 = storage.save_processed_file(790, markdown_content, "Markdown Test", "Validation")
        
        assert Path(result_path2).exists()
        assert "Markdown format" in caplog.text
    
    @pytest.mark.unit
    def test_save_processed_file_content_preservation(self, tmp_path):
        """Test that content is preserved exactly including Unicode"""
        storage = ProcessedStorage(str(tmp_path))
        
        # Test various content types similar to RawStorage
        test_contents = [
            '{"project": "ASCII", "status": "ok"}',
            '{"project": "中文項目", "emoji": "😀"}',
            '# Multi\n## Line\n### Content',
            "Complex content with émöjís 🚀 and unicode",
        ]
        
        for i, content in enumerate(test_contents):
            result_path = storage.save_processed_file(i + 1000, content, "test", "project")
            
            with Path(result_path).open('r', encoding='utf-8') as f:
                saved_content = f.read()
            
            assert saved_content == content


class TestProcessedStorageErrorHandling:
    """Test error handling (mirrors RawStorage)"""
    
    @pytest.mark.unit
    def test_save_processed_file_disk_full_error(self, tmp_path):
        """Test handling of disk full error"""
        storage = ProcessedStorage(str(tmp_path))
        
        # Mock OSError with ENOSPC
        def mock_write_error(*args, **kwargs):
            error = OSError("No space left on device")
            error.errno = 28  # ENOSPC
            raise error
        
        with patch('tempfile.NamedTemporaryFile', side_effect=mock_write_error):
            with pytest.raises(FileSystemError) as exc_info:
                storage.save_processed_file(123, "content", "title", "project")
            
            assert exc_info.value.error_type == ErrorType.DISK_FULL_ERROR
            assert "write_processed_file" in exc_info.value.operation
    
    @pytest.mark.unit
    def test_save_processed_file_permission_error(self, tmp_path):
        """Test handling of permission error"""
        storage = ProcessedStorage(str(tmp_path))
        
        # Mock PermissionError
        def mock_permission_error(*args, **kwargs):
            raise PermissionError("Permission denied")
        
        with patch('tempfile.NamedTemporaryFile', side_effect=mock_permission_error):
            with pytest.raises(FileSystemError) as exc_info:
                storage.save_processed_file(123, "content", "title", "project")
            
            assert exc_info.value.error_type == ErrorType.FILE_PERMISSION_ERROR
            assert "write_processed_file" in exc_info.value.operation


class TestProcessedStorageIntegration:
    """Integration tests with tmp_output_dir fixture"""
    
    @pytest.mark.unit
    def test_integration_with_tmp_output_dir_fixture(self, tmp_output_dir):
        """Test ProcessedStorage works with tmp_output_dir fixture"""
        # Get processed directory from fixture
        processed_dir = tmp_output_dir / "processed"
        storage = ProcessedStorage(str(processed_dir))
        
        content = '{"test": "integration", "fixture": true}'
        result_path = storage.save_processed_file(42, content, "Integration Test", "TestSuite")
        
        # Verify file is in expected location
        assert str(tmp_output_dir) in result_path
        assert "processed" in result_path
        assert "_processed.md" in result_path
        assert Path(result_path).exists()
        
        # Verify content
        with Path(result_path).open('r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content
    
    @pytest.mark.unit
    def test_processed_vs_raw_filename_difference(self, tmp_output_dir):
        """Test that ProcessedStorage and RawStorage create different filenames"""
        from src.storage.raw_storage import RawStorage
        
        raw_storage = RawStorage(str(tmp_output_dir / "raw"))
        processed_storage = ProcessedStorage(str(tmp_output_dir / "processed"))
        
        content = "Same content for both"
        
        raw_path = raw_storage.save_markdown_file(999, content, "Compare", "Test")
        processed_path = processed_storage.save_processed_file(999, content, "Compare", "Test")
        
        raw_filename = Path(raw_path).name
        processed_filename = Path(processed_path).name
        
        # Should differ only by _processed suffix
        assert raw_filename == "999_test_compare.md"
        assert processed_filename == "999_test_compare_processed.md"
        assert raw_filename != processed_filename
