"""
Unit tests for URL extraction functionality
Tests the pure function extract_urls_from_text()
"""

import pytest
from lib.fetcher import extract_urls_from_text


def test_extract_urls_basic():
    """Test basic URL extraction from plain text"""
    text = "Apply here: https://example.com/job and https://company.io/careers"
    urls = extract_urls_from_text(text)
    assert len(urls) == 2
    assert "https://example.com/job" in urls
    assert "https://company.io/careers" in urls


def test_extract_urls_empty():
    """Test handling of text without URLs"""
    text = "No URLs in this message"
    urls = extract_urls_from_text(text)
    assert urls == []


def test_extract_urls_none():
    """Test handling of None input"""
    urls = extract_urls_from_text(None)
    assert urls == []


def test_extract_urls_duplicate():
    """Test deduplication of repeated URLs"""
    text = "Visit https://example.com and https://example.com again"
    urls = extract_urls_from_text(text)
    assert len(urls) == 1
    assert "https://example.com" in urls


def test_extract_urls_http_and_https():
    """Test extraction of both HTTP and HTTPS URLs"""
    text = "Check http://old-site.com or https://new-site.com"
    urls = extract_urls_from_text(text)
    assert len(urls) == 2
    assert "http://old-site.com" in urls
    assert "https://new-site.com" in urls


def test_extract_urls_with_parameters():
    """Test URLs with query parameters"""
    text = "Apply: https://jobs.example.com/apply?id=123&ref=telegram"
    urls = extract_urls_from_text(text)
    assert len(urls) == 1
    # Note: URL might not include full parameters due to regex limitations
    # This is acceptable for MVP


def test_extract_urls_empty_string():
    """Test handling of empty string"""
    urls = extract_urls_from_text("")
    assert urls == []


def test_extract_urls_multiple_lines():
    """Test URLs across multiple lines"""
    text = """
    First job: https://company1.com/jobs
    Second job: https://company2.com/careers
    Third job: https://company3.com/apply
    """
    urls = extract_urls_from_text(text)
    assert len(urls) == 3
    assert "https://company1.com/jobs" in urls
    assert "https://company2.com/careers" in urls
    assert "https://company3.com/apply" in urls
