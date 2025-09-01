"""
Unit tests for src.phase6.utils.timezone module.

Tests timezone parsing, time normalization, compact timestamps, and edge cases.
"""
import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
import sys
from pathlib import Path

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.utils.timezone import (
    now_utc_iso, compact_ts, parse_tz_offset, normalize_time
)


class TestNowUtcIso:
    """Test UTC timestamp generation."""
    
    def test_now_utc_iso_format(self):
        """Test now_utc_iso returns proper ISO format with Z suffix."""
        result = now_utc_iso()
        
        # Should end with Z, not +00:00
        assert result.endswith("Z")
        assert "+00:00" not in result
        
        # Should be parseable as ISO timestamp
        datetime.fromisoformat(result.replace("Z", "+00:00"))


class TestCompactTs:
    """Test compact timestamp formatting."""
    
    def test_compact_ts_format(self):
        """Test compact timestamp format."""
        iso_ts = "2025-09-01T14:30:45+00:00"
        result = compact_ts(iso_ts)
        assert result == "20250901T143045Z"
    
    def test_compact_ts_with_timezone_conversion(self):
        """Test compact timestamp with timezone conversion."""
        # Input in +08:00, should convert to UTC
        iso_ts = "2025-09-01T22:30:45+08:00"  # 14:30:45 UTC
        result = compact_ts(iso_ts)
        assert result == "20250901T143045Z"
    
    def test_compact_ts_z_suffix(self):
        """Test compact timestamp with Z suffix input."""
        iso_ts = "2025-09-01T14:30:45Z"
        result = compact_ts(iso_ts)
        assert result == "20250901T143045Z"


class TestParseTzOffset:
    """Test timezone offset parsing."""
    
    def test_positive_offset(self):
        """Test parsing positive timezone offset."""
        tz = parse_tz_offset("+08:00")
        expected = timezone(timedelta(hours=8))
        assert tz == expected
    
    def test_negative_offset(self):
        """Test parsing negative timezone offset."""
        tz = parse_tz_offset("-05:00")
        expected = timezone(timedelta(hours=-5))
        assert tz == expected
    
    def test_utc_offset(self):
        """Test parsing UTC offset."""
        tz = parse_tz_offset("+00:00")
        assert tz == timezone.utc
        
        tz = parse_tz_offset("-00:00")
        assert tz == timezone.utc
    
    def test_invalid_offset_defaults_to_utc(self):
        """Test invalid offset defaults to UTC."""
        assert parse_tz_offset("invalid") == timezone.utc
        assert parse_tz_offset("") == timezone.utc
        assert parse_tz_offset(None) == timezone.utc
        assert parse_tz_offset("+2500") == timezone.utc  # Invalid format
    
    def test_whitespace_handling(self):
        """Test whitespace in offset is handled."""
        tz = parse_tz_offset("  +08:00  ")
        expected = timezone(timedelta(hours=8))
        assert tz == expected


class TestNormalizeTime:
    """Test time normalization with timezone fallback."""
    
    def test_normalize_time_with_timezone(self):
        """Test normalizing time that already has timezone."""
        input_time = "2025-09-01T14:30:45+08:00"
        result = normalize_time(input_time, "+00:00")
        
        # Should convert to UTC and use Z suffix
        assert result == "2025-09-01T06:30:45Z"
    
    def test_normalize_time_without_timezone(self):
        """Test normalizing time without timezone uses fallback."""
        input_time = "2025-09-01 14:30:45"  # No timezone
        result = normalize_time(input_time, "+08:00")
        
        # Should apply +08:00 fallback, then convert to UTC
        assert result == "2025-09-01T06:30:45Z"
    
    def test_normalize_time_utc_fallback(self):
        """Test normalizing time with UTC fallback."""
        input_time = "2025-09-01 14:30:45"
        result = normalize_time(input_time, "+00:00")
        
        # Should apply UTC fallback
        assert result == "2025-09-01T14:30:45Z"
    
    def test_normalize_time_invalid_input(self):
        """Test normalizing invalid time input returns None."""
        assert normalize_time("invalid-date", "+00:00") is None
        assert normalize_time("", "+00:00") is None
        assert normalize_time("   ", "+00:00") is None
        assert normalize_time(None, "+00:00") is None
    
    def test_normalize_time_edge_cases(self):
        """Test edge cases in time normalization."""
        # Date only
        result = normalize_time("2025-09-01", "+00:00")
        assert result == "2025-09-01T00:00:00Z"
        
        # Different date formats
        result = normalize_time("Sep 1, 2025 2:30 PM", "+00:00")
        assert result == "2025-09-01T14:30:00Z"
    
    def test_normalize_time_dst_aware(self):
        """Test timezone handling preserves original timezone info."""
        # Summer time (DST)
        summer_time = "2025-07-01T14:30:45+02:00"  # CEST
        result = normalize_time(summer_time, "+00:00")
        assert result == "2025-07-01T12:30:45Z"
        
        # Winter time (non-DST)  
        winter_time = "2025-01-01T14:30:45+01:00"  # CET
        result = normalize_time(winter_time, "+00:00")
        assert result == "2025-01-01T13:30:45Z"
