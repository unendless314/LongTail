"""
Tests for storage.raw_storage - filename rules, dirs, idempotency
"""

import pytest


class TestRawStorage:
    """Test cases for RawStorage"""
    
    @pytest.mark.unit
    def test_save_markdown_file_success(self):
        """Test save_markdown_file successfully saves file"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_save_markdown_file_filename_rules(self):
        """Test save_markdown_file follows filename naming rules: {id}_{project}_{safe_title}.md"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_save_markdown_file_safe_title_sanitization(self):
        """Test save_markdown_file sanitizes special characters in title"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_save_markdown_file_directory_creation(self):
        """Test save_markdown_file creates output directory if not exists"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_save_markdown_file_content_integrity(self):
        """Test save_markdown_file preserves content integrity"""
        pytest.fail("待實作（重要功能）")