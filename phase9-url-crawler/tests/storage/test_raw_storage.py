"""
Tests for storage.raw_storage - filename rules, dirs, idempotency

Tests RawStorage class functionality including:
- Constructor validation and directory creation
- Filename sanitization and collision handling
- Content preservation and atomic writes
- Error mapping and exception handling
"""

import os
import stat
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

import sys
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.storage.raw_storage import RawStorage
from src.errors import FileSystemError, ErrorType


class TestRawStorageConstructor:
    """Test RawStorage constructor and initialization"""
    
    @pytest.mark.unit
    def test_constructor_with_valid_directory(self, tmp_path):
        """Test constructor creates RawStorage with valid directory"""
        storage_dir = tmp_path / "raw"
        
        storage = RawStorage(str(storage_dir))
        
        assert storage.output_dir == storage_dir
        assert storage.collision_strategy == 'overwrite'
        assert storage_dir.exists()
    
    @pytest.mark.unit
    def test_constructor_creates_parent_directories(self, tmp_path):
        """Test constructor creates parent directories if they don't exist"""
        deep_dir = tmp_path / "level1" / "level2" / "raw"
        
        storage = RawStorage(str(deep_dir))
        
        assert deep_dir.exists()
        assert storage.output_dir == deep_dir
    
    @pytest.mark.unit
    def test_constructor_collision_strategy_options(self, tmp_path):
        """Test constructor accepts different collision strategies"""
        storage_dir = tmp_path / "raw"
        
        for strategy in ['overwrite', 'skip', 'increment']:
            storage = RawStorage(str(storage_dir), collision_strategy=strategy)
            assert storage.collision_strategy == strategy
    
    @pytest.mark.unit
    @patch('os.access', return_value=False)
    def test_constructor_permission_error(self, mock_access, tmp_path):
        """Test constructor raises FileSystemError for permission issues"""
        storage_dir = tmp_path / "raw"
        storage_dir.mkdir(parents=True)
        
        with pytest.raises(FileSystemError) as exc_info:
            RawStorage(str(storage_dir))
        
        assert exc_info.value.error_type == ErrorType.FILE_PERMISSION_ERROR
        assert "not writable" in str(exc_info.value)


class TestRawStorageValidation:
    """Test input validation methods"""
    
    @pytest.mark.unit
    def test_validate_inputs_success(self, tmp_path):
        """Test _validate_inputs with valid inputs"""
        storage = RawStorage(str(tmp_path))
        
        # Should not raise exception
        storage._validate_inputs(123, "Valid content", "Title", "Project")
    
    @pytest.mark.unit
    def test_validate_inputs_invalid_article_id(self, tmp_path):
        """Test _validate_inputs with invalid article_id"""
        storage = RawStorage(str(tmp_path))
        
        # Negative ID
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(-1, "Content", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
        
        # Zero ID
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(0, "Content", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
        
        # Non-integer ID
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs("123", "Content", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
    
    @pytest.mark.unit
    def test_validate_inputs_invalid_content(self, tmp_path):
        """Test _validate_inputs with invalid content"""
        storage = RawStorage(str(tmp_path))
        
        # Empty content
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, "", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
        
        # Whitespace only content
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, "   \n\t  ", "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
        
        # Non-string content
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, None, "Title", "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
    
    @pytest.mark.unit
    def test_validate_inputs_accepts_empty_title_project(self, tmp_path):
        """Test _validate_inputs accepts empty title and project (will be sanitized)"""
        storage = RawStorage(str(tmp_path))
        
        # Empty strings are acceptable - will be sanitized to 'untitled'
        storage._validate_inputs(123, "Content", "", "")
        storage._validate_inputs(123, "Content", "   ", "   ")
    
    @pytest.mark.unit
    def test_validate_inputs_non_string_title_project(self, tmp_path):
        """Test _validate_inputs with non-string title/project"""
        storage = RawStorage(str(tmp_path))
        
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, "Content", None, "Project")
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR
        
        with pytest.raises(FileSystemError) as exc_info:
            storage._validate_inputs(123, "Content", "Title", 123)
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR


class TestRawStorageFileOperations:
    """Test core file operations of RawStorage"""
    
    @pytest.mark.unit
    def test_save_markdown_file_success(self, tmp_path):
        """Test save_markdown_file successfully saves file"""
        storage = RawStorage(str(tmp_path))
        content = "# Test Content\n\nThis is a test markdown file."
        
        result_path = storage.save_markdown_file(123, content, "Test Title", "TestProject")
        
        # Verify file was created
        result_file = Path(result_path)
        assert result_file.exists()
        assert result_file.is_file()
        
        # Verify filename format
        assert result_file.name == "123_testproject_test-title.md"
        
        # Verify content
        with result_file.open('r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content
    
    @pytest.mark.unit
    def test_save_markdown_file_filename_sanitization(self, tmp_path):
        """Test filename sanitization for special characters"""
        storage = RawStorage(str(tmp_path))
        content = "Test content"
        
        # Test various special characters
        test_cases = [
            ("Title with spaces!", "title-with-spaces"),
            ("Title/with\\slashes", "titlewithslashes"),
            ("Title with\x00null", "title-with"),
            ("中文標題", "中文標題"),  # Unicode should be preserved
            ("", "untitled"),  # Empty title
            ("   ", "untitled"),  # Whitespace only
        ]
        
        for title, expected_part in test_cases:
            result_path = storage.save_markdown_file(123, content, title, "project")
            filename = Path(result_path).name
            assert expected_part in filename
    
    @pytest.mark.unit
    def test_save_markdown_file_content_preservation(self, tmp_path):
        """Test that content is preserved exactly including Unicode"""
        storage = RawStorage(str(tmp_path))
        
        # Test various content types
        test_contents = [
            "Simple ASCII content",
            "中文內容 with Unicode",
            "Content\nwith\nmultiple\nlines",
            "Content with émöjís 😀",
            "\t\nWhitespace\tpreservation\n\t",
        ]
        
        for i, content in enumerate(test_contents):
            result_path = storage.save_markdown_file(i + 1, content, "test", "project")
            
            with Path(result_path).open('r', encoding='utf-8') as f:
                saved_content = f.read()
            
            assert saved_content == content
    
    @pytest.mark.unit
    def test_save_markdown_file_collision_overwrite(self, tmp_path):
        """Test overwrite collision strategy (default)"""
        storage = RawStorage(str(tmp_path), collision_strategy='overwrite')
        
        # Save initial file
        content1 = "First content"
        path1 = storage.save_markdown_file(123, content1, "test", "project")
        
        # Save again with different content - should overwrite
        content2 = "Second content"
        path2 = storage.save_markdown_file(123, content2, "test", "project")
        
        # Should be same path
        assert path1 == path2
        
        # Content should be updated
        with Path(path2).open('r', encoding='utf-8') as f:
            final_content = f.read()
        assert final_content == content2
    
    @pytest.mark.unit
    def test_save_markdown_file_collision_skip(self, tmp_path):
        """Test skip collision strategy"""
        storage = RawStorage(str(tmp_path), collision_strategy='skip')
        
        # Save initial file
        content1 = "First content"
        path1 = storage.save_markdown_file(123, content1, "test", "project")
        
        # Save again with different content - should skip
        content2 = "Second content"
        path2 = storage.save_markdown_file(123, content2, "test", "project")
        
        # Should be same path
        assert path1 == path2
        
        # Original content should be preserved
        with Path(path2).open('r', encoding='utf-8') as f:
            final_content = f.read()
        assert final_content == content1
    
    @pytest.mark.unit
    def test_save_markdown_file_collision_increment(self, tmp_path):
        """Test increment collision strategy"""
        storage = RawStorage(str(tmp_path), collision_strategy='increment')
        
        # Save multiple files with same parameters
        paths = []
        for i in range(3):
            content = f"Content {i + 1}"
            path = storage.save_markdown_file(123, content, "test", "project")
            paths.append(path)
        
        # Should create different files
        assert len(set(paths)) == 3
        
        # Check filenames
        filenames = [Path(p).name for p in paths]
        assert "123_project_test.md" in filenames
        assert "123_project_test_1.md" in filenames
        assert "123_project_test_2.md" in filenames
        
        # Check content integrity
        for i, path in enumerate(paths):
            with Path(path).open('r', encoding='utf-8') as f:
                content = f.read()
            assert content == f"Content {i + 1}"


class TestRawStorageErrorHandling:
    """Test error handling and exception mapping"""
    
    @pytest.mark.unit
    def test_save_markdown_file_disk_full_error(self, tmp_path, monkeypatch):
        """Test handling of disk full error (ENOSPC)"""
        storage = RawStorage(str(tmp_path))
        
        # Mock OSError with ENOSPC
        def mock_write_error(*args, **kwargs):
            error = OSError("No space left on device")
            error.errno = 28  # ENOSPC
            raise error
        
        with patch('tempfile.NamedTemporaryFile', side_effect=mock_write_error):
            with pytest.raises(FileSystemError) as exc_info:
                storage.save_markdown_file(123, "content", "title", "project")
            
            assert exc_info.value.error_type == ErrorType.DISK_FULL_ERROR
            assert "write_file" in exc_info.value.operation
    
    @pytest.mark.unit
    def test_save_markdown_file_permission_error(self, tmp_path, monkeypatch):
        """Test handling of permission error"""
        storage = RawStorage(str(tmp_path))
        
        # Mock PermissionError
        def mock_permission_error(*args, **kwargs):
            raise PermissionError("Permission denied")
        
        with patch('tempfile.NamedTemporaryFile', side_effect=mock_permission_error):
            with pytest.raises(FileSystemError) as exc_info:
                storage.save_markdown_file(123, "content", "title", "project")
            
            assert exc_info.value.error_type == ErrorType.FILE_PERMISSION_ERROR
            assert "write_file" in exc_info.value.operation
    
    @pytest.mark.unit
    def test_save_markdown_file_generic_os_error(self, tmp_path):
        """Test handling of generic OSError"""
        storage = RawStorage(str(tmp_path))
        
        # Mock generic OSError
        def mock_os_error(*args, **kwargs):
            raise OSError("Generic OS error")
        
        with patch('tempfile.NamedTemporaryFile', side_effect=mock_os_error):
            with pytest.raises(FileSystemError) as exc_info:
                storage.save_markdown_file(123, "content", "title", "project")
            
            assert exc_info.value.error_type == ErrorType.STORAGE_ERROR
            assert "write_file" in exc_info.value.operation


class TestRawStorageIntegration:
    """Integration tests with tmp_output_dir fixture"""
    
    @pytest.mark.unit
    def test_integration_with_tmp_output_dir_fixture(self, tmp_output_dir):
        """Test RawStorage works with tmp_output_dir fixture"""
        # Get raw directory from fixture
        raw_dir = tmp_output_dir / "raw"
        storage = RawStorage(str(raw_dir))
        
        content = "# Integration Test\n\nTesting with fixture."
        result_path = storage.save_markdown_file(42, content, "Integration Test", "TestSuite")
        
        # Verify file is in expected location
        assert str(tmp_output_dir) in result_path
        assert "raw" in result_path
        assert Path(result_path).exists()
        
        # Verify content
        with Path(result_path).open('r', encoding='utf-8') as f:
            saved_content = f.read()
        assert saved_content == content
