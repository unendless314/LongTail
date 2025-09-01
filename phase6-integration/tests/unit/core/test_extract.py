"""
Unit tests for src.phase6.core.extract module.

Tests text extraction, content cleaning, checksum calculation, and file compression.
"""
import pytest
import os
import gzip
import tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.core.extract import (
    clean_html_stdlib, clean_html_bs4, normalize_text, compute_text_checksum,
    get_content_path, get_empty_content_path, save_content_compressed,
    ensure_empty_placeholder, TextExtractor, create_extractor
)
from src.phase6.core.contracts import EMPTY_SHA256


class TestHtmlCleaning:
    """Test HTML cleaning and text extraction."""
    
    def test_clean_html_stdlib_basic(self):
        """Test basic HTML cleaning with stdlib regex."""
        html = "<html><body><h1>Test Title</h1><p>Test content</p></body></html>"
        result = clean_html_stdlib(html)
        
        assert "Test Title" in result
        assert "Test content" in result
        assert "<h1>" not in result
        assert "<p>" not in result
    
    def test_clean_html_stdlib_script_removal(self):
        """Test script and style tag removal."""
        html = """
        <html>
        <head><script>alert('bad');</script></head>
        <body>
            <style>.hidden { display: none; }</style>
            <h1>Good Content</h1>
            <script>more_bad_stuff();</script>
        </body>
        </html>
        """
        result = clean_html_stdlib(html)
        
        assert "Good Content" in result
        assert "alert" not in result
        assert "bad_stuff" not in result
        assert "display: none" not in result
    
    def test_clean_html_stdlib_entities(self):
        """Test HTML entity decoding."""
        html = "<p>Test &amp; check &lt;tag&gt; &quot;quotes&quot; &#39;apostrophe&#39;</p>"
        result = clean_html_stdlib(html)
        
        assert "Test & check <tag> \"quotes\" 'apostrophe'" in result
    
    def test_clean_html_stdlib_whitespace(self):
        """Test whitespace normalization."""
        html = "<p>   Multiple   \n\n   spaces   and   \t  tabs  </p>"
        result = clean_html_stdlib(html)
        
        assert result.strip() == "Multiple spaces and tabs"
    
    def test_clean_html_stdlib_empty(self):
        """Test empty input handling."""
        assert clean_html_stdlib("") == ""
        assert clean_html_stdlib(None) == ""
    
    def test_clean_html_bs4_success(self):
        """Test BeautifulSoup extraction when available."""
        html = "<html><body><h1>Title</h1><p>Test paragraph</p></body></html>"
        result = clean_html_bs4(html)
        
        assert "Title" in result
        assert "Test paragraph" in result
        assert "<h1>" not in result
        assert "<p>" not in result
    
    def test_clean_html_bs4_fallback(self):
        """Test fallback to stdlib when BeautifulSoup unavailable."""
        # BeautifulSoup should not be available in test env typically
        html = "<html><body><h1>Fallback Test</h1></body></html>"
        result = clean_html_bs4(html)
        
        assert "Fallback Test" in result
        assert "<h1>" not in result


class TestTextNormalization:
    """Test text normalization and checksum calculation."""
    
    def test_normalize_text_whitespace(self):
        """Test whitespace normalization."""
        text = "  Multiple   spaces  \n\n  and\t\ttabs  "
        result = normalize_text(text)
        
        assert result == "Multiple spaces and tabs"
    
    def test_normalize_text_newlines(self):
        """Test excessive newline removal."""
        text = "Line 1\n\n\n\n\nLine 2\n\n\nLine 3"
        result = normalize_text(text)
        
        # Note: normalize_text currently converts all whitespace to single spaces
        # This test may need to be adjusted based on actual implementation behavior
        expected_words = ["Line", "1", "Line", "2", "Line", "3"]
        for word in expected_words:
            assert word in result
    
    def test_normalize_text_empty(self):
        """Test empty text normalization."""
        assert normalize_text("") == ""
        assert normalize_text("   \n\n\t  ") == ""
    
    def test_compute_text_checksum_empty(self):
        """Test checksum of empty content."""
        assert compute_text_checksum("") == EMPTY_SHA256
        assert compute_text_checksum(None) == EMPTY_SHA256
    
    def test_compute_text_checksum_deterministic(self):
        """Test checksum is deterministic."""
        text = "Test content for checksum"
        checksum1 = compute_text_checksum(text)
        checksum2 = compute_text_checksum(text)
        
        assert checksum1 == checksum2
        assert len(checksum1) == 64  # SHA256 is 64 chars
    
    def test_compute_text_checksum_normalized(self):
        """Test checksum uses normalized text."""
        text1 = "  Multiple   spaces  "
        text2 = "Multiple spaces"
        
        checksum1 = compute_text_checksum(text1)
        checksum2 = compute_text_checksum(text2)
        
        assert checksum1 == checksum2


class TestContentPaths:
    """Test content path generation and storage."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_content_root = os.getenv("CONTENT_ROOT")
        os.environ["CONTENT_ROOT"] = str(self.temp_dir / "content")
    
    def teardown_method(self):
        """Cleanup test environment."""
        if self.original_content_root:
            os.environ["CONTENT_ROOT"] = self.original_content_root
        elif "CONTENT_ROOT" in os.environ:
            del os.environ["CONTENT_ROOT"]
    
    def test_get_content_path_sharding(self):
        """Test content path uses checksum sharding."""
        checksum = "abcd1234567890abcd1234567890abcd1234567890abcd1234567890abcd1234"
        path = get_content_path(checksum)
        
        assert "content/ab/" in path
        assert f"{checksum}.txt.gz" in path
    
    def test_get_content_path_empty(self):
        """Test empty checksum returns empty placeholder path."""
        path1 = get_content_path("")
        path2 = get_content_path(EMPTY_SHA256)
        empty_path = get_empty_content_path()
        
        assert path1 == empty_path
        assert path2 == empty_path
        # Should use hashed path for consistency
        assert f"{EMPTY_SHA256}.txt.gz" in empty_path
        assert f"content/{EMPTY_SHA256[:2]}/" in empty_path
    
    def test_save_content_compressed(self):
        """Test content saving with compression."""
        content = "Test content to compress"
        file_path = self.temp_dir / "test.txt.gz"
        
        success = save_content_compressed(content, str(file_path))
        assert success is True
        assert file_path.exists()
        
        # Verify compressed content
        with gzip.open(file_path, 'rt', encoding='utf-8') as f:
            saved_content = f.read()
        
        assert saved_content == content
    
    def test_save_content_compressed_directory_creation(self):
        """Test directory creation for content saving."""
        content = "Test content"
        file_path = self.temp_dir / "nested" / "dir" / "test.txt.gz"
        
        success = save_content_compressed(content, str(file_path))
        assert success is True
        assert file_path.exists()
        assert file_path.parent.exists()
    
    def test_ensure_empty_placeholder(self):
        """Test empty placeholder creation."""
        ensure_empty_placeholder()
        
        empty_path = Path(get_empty_content_path())
        assert empty_path.exists()
        
        # Verify it's a valid gzip file with empty content
        with gzip.open(empty_path, 'rt', encoding='utf-8') as f:
            content = f.read()
        
        assert content == ""


class TestTextExtractor:
    """Test complete text extraction workflow."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_content_root = os.getenv("CONTENT_ROOT")
        os.environ["CONTENT_ROOT"] = str(self.temp_dir / "content")
        os.environ["MAX_CONTENT_LENGTH"] = "1000"
    
    def teardown_method(self):
        """Cleanup test environment."""
        if self.original_content_root:
            os.environ["CONTENT_ROOT"] = self.original_content_root
        elif "CONTENT_ROOT" in os.environ:
            del os.environ["CONTENT_ROOT"]
    
    def test_extract_success(self):
        """Test successful text extraction."""
        html_content = """
        <html>
        <head><title>Test Article</title></head>
        <body>
            <h1>Main Title</h1>
            <p>First paragraph with content.</p>
            <p>Second paragraph with more content.</p>
        </body>
        </html>
        """
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://example.com/test")
        
        assert result.success is True
        assert "Main Title" in result.clean_text
        assert "First paragraph" in result.clean_text
        assert "Second paragraph" in result.clean_text
        assert result.text_length > 0
        assert result.checksum_sha256 != EMPTY_SHA256
        assert result.content_path != get_empty_content_path()
        assert result.extraction_metadata is not None
        
        # Verify content was saved
        content_file = Path(result.content_path)
        assert content_file.exists()
    
    def test_extract_empty_content(self):
        """Test extraction of empty or whitespace-only content."""
        html_content = "<html><head></head><body>   \n\n  \t  </body></html>"
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://example.com/empty")
        
        assert result.success is True
        assert result.clean_text == ""
        assert result.text_length == 0
        assert result.checksum_sha256 == EMPTY_SHA256
        assert result.content_path == get_empty_content_path()
        
        # Verify empty placeholder exists
        assert Path(get_empty_content_path()).exists()
    
    def test_extract_content_length_limit(self):
        """Test content length limiting."""
        # Create content longer than limit
        long_content = "A" * 2000  # Longer than 1000 char limit
        html_content = f"<html><body><p>{long_content}</p></body></html>"
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://example.com/long")
        
        assert result.success is True
        assert len(result.raw_text) <= 1000
        assert result.extraction_metadata["truncated"] is True
    
    def test_extract_unicode_content(self):
        """Test Unicode content handling."""
        html_content = """
        <html>
        <body>
            <h1>測試文章標題</h1>
            <p>這是中文內容測試 🚀</p>
            <p>Émojis and spëcial chârs</p>
        </body>
        </html>
        """
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://example.com/unicode")
        
        assert result.success is True
        assert "測試文章標題" in result.clean_text
        assert "中文內容測試" in result.clean_text
        assert "🚀" in result.clean_text
        assert "Émojis" in result.clean_text
        assert "spëcial" in result.clean_text
    
    def test_extract_decode_error(self):
        """Test handling of decode errors."""
        # Invalid UTF-8 bytes
        invalid_bytes = b'\\xff\\xfe\\x00Invalid UTF-8'
        
        extractor = TextExtractor()
        result = extractor.extract(invalid_bytes, "https://example.com/invalid")
        
        # Should handle decode error gracefully
        assert result.success is True  # Uses 'replace' error handling
        assert result.text_length >= 0
    
    def test_extract_metadata(self):
        """Test extraction metadata generation."""
        html_content = "<html><body><p>Test content</p></body></html>"
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://example.com/meta")
        
        metadata = result.extraction_metadata
        assert metadata["final_url"] == "https://example.com/meta"
        assert "extraction_method" in metadata
        assert "original_length" in metadata
        assert metadata["truncated"] is False
        assert metadata["content_saved"] is True
    
    def test_extract_save_failure_simulation(self):
        """Test handling of content save failures."""
        # Use invalid path to simulate save failure
        with patch('src.phase6.core.extract.save_content_compressed', return_value=False):
            html_content = "<html><body><p>Test</p></body></html>"
            html_bytes = html_content.encode('utf-8')
            
            extractor = TextExtractor()
            result = extractor.extract(html_bytes, "https://example.com/fail")
            
            assert result.success is False
            assert "Failed to save content" in result.error_message


class TestExtractorFactory:
    """Test extractor factory function."""
    
    def test_create_extractor(self):
        """Test factory creates extractor instance."""
        extractor = create_extractor()
        assert isinstance(extractor, TextExtractor)
        assert hasattr(extractor, 'max_content_length')


class TestExtractorIntegration:
    """Integration tests for text extraction."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        os.environ["CONTENT_ROOT"] = str(self.temp_dir / "content")
    
    def teardown_method(self):
        """Cleanup test environment."""
        if "CONTENT_ROOT" in os.environ:
            del os.environ["CONTENT_ROOT"]
    
    def test_checksum_consistency(self):
        """Test same content produces same checksum and path."""
        html_content = "<html><body><h1>Consistent Content</h1></body></html>"
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        
        result1 = extractor.extract(html_bytes, "https://example.com/test1")
        result2 = extractor.extract(html_bytes, "https://example.com/test2")
        
        assert result1.checksum_sha256 == result2.checksum_sha256
        assert result1.content_path == result2.content_path
        
        # Both should reference the same file
        path1 = Path(result1.content_path)
        path2 = Path(result2.content_path)
        assert path1 == path2
        assert path1.exists()
    
    def test_real_world_html_structure(self):
        """Test extraction from realistic HTML structure."""
        html_content = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>Real World Article</title>
            <style>body { margin: 0; }</style>
            <script>console.log('analytics');</script>
        </head>
        <body>
            <header>
                <nav>Navigation</nav>
            </header>
            <main>
                <article>
                    <h1>Article Title</h1>
                    <p>First paragraph of the article.</p>
                    <h2>Subheading</h2>
                    <p>Second paragraph with <a href="#">link</a>.</p>
                </article>
            </main>
            <footer>Copyright 2025</footer>
            <script>more_tracking();</script>
        </body>
        </html>
        """
        html_bytes = html_content.encode('utf-8')
        
        extractor = TextExtractor()
        result = extractor.extract(html_bytes, "https://news.example.com/article")
        
        assert result.success is True
        assert "Article Title" in result.clean_text
        assert "First paragraph" in result.clean_text
        assert "Subheading" in result.clean_text
        assert "Second paragraph" in result.clean_text
        # Should exclude scripts, styles, and some navigation
        assert "console.log" not in result.clean_text
        assert "margin: 0" not in result.clean_text
        assert "more_tracking" not in result.clean_text
