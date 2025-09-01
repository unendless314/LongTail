"""
Unit tests for src.phase6.utils.events module.

Tests event writing to JSONL format and file handling.
"""
import pytest
import json
import tempfile
from pathlib import Path
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.utils.events import write_events


class TestWriteEvents:
    """Test event writing functionality."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        # Change to temp directory to control where logs/ is created
        self.original_cwd = Path.cwd()
        import os
        os.chdir(self.temp_dir)
    
    def teardown_method(self):
        """Cleanup test environment."""
        import os
        os.chdir(self.original_cwd)
    
    def test_write_events_creates_logs_directory(self):
        """Test write_events creates logs directory if it doesn't exist."""
        run_id = "20250901-abc123"
        events = [
            {"ts": "2025-09-01T10:00:00Z", "level": "info", "event": "start"},
            {"ts": "2025-09-01T10:01:00Z", "level": "warn", "event": "warning"}
        ]
        
        write_events(run_id, events)
        
        logs_dir = Path("logs")
        assert logs_dir.exists()
        assert logs_dir.is_dir()
    
    def test_write_events_jsonl_format(self):
        """Test events are written in proper JSONL format."""
        run_id = "20250901-abc123"
        events = [
            {"ts": "2025-09-01T10:00:00Z", "level": "info", "event": "start", "data": {"key": "value"}},
            {"ts": "2025-09-01T10:01:00Z", "level": "error", "event": "failure", "error": "Something went wrong"}
        ]
        
        write_events(run_id, events)
        
        event_file = Path("logs") / f"{run_id}.events.jsonl"
        assert event_file.exists()
        
        # Read and verify JSONL format
        lines = event_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        
        # Each line should be valid JSON
        event1 = json.loads(lines[0])
        event2 = json.loads(lines[1])
        
        assert event1["ts"] == "2025-09-01T10:00:00Z"
        assert event1["level"] == "info"
        assert event1["event"] == "start"
        assert event1["data"] == {"key": "value"}
        
        assert event2["ts"] == "2025-09-01T10:01:00Z"
        assert event2["level"] == "error"
        assert event2["event"] == "failure"
        assert event2["error"] == "Something went wrong"
    
    def test_write_events_unicode_handling(self):
        """Test proper Unicode handling in events."""
        run_id = "20250901-測試"
        events = [
            {"ts": "2025-09-01T10:00:00Z", "level": "info", "event": "測試事件", "message": "Unicode 測試 🚀"}
        ]
        
        write_events(run_id, events)
        
        event_file = Path("logs") / f"{run_id}.events.jsonl"
        lines = event_file.read_text(encoding="utf-8").strip().split("\n")
        
        event = json.loads(lines[0])
        assert event["event"] == "測試事件"
        assert event["message"] == "Unicode 測試 🚀"
    
    def test_write_events_empty_list(self):
        """Test writing empty events list creates empty file."""
        run_id = "20250901-empty"
        events = []
        
        write_events(run_id, events)
        
        event_file = Path("logs") / f"{run_id}.events.jsonl"
        assert event_file.exists()
        
        content = event_file.read_text(encoding="utf-8")
        assert content == ""  # Empty file
    
    def test_write_events_overwrite_existing(self):
        """Test writing events overwrites existing file."""
        run_id = "20250901-overwrite"
        
        # Write first set of events
        events1 = [{"ts": "2025-09-01T10:00:00Z", "level": "info", "event": "first"}]
        write_events(run_id, events1)
        
        event_file = Path("logs") / f"{run_id}.events.jsonl"
        lines1 = event_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines1) == 1
        
        # Write second set of events (should overwrite)
        events2 = [
            {"ts": "2025-09-01T10:02:00Z", "level": "info", "event": "second"},
            {"ts": "2025-09-01T10:03:00Z", "level": "info", "event": "third"}
        ]
        write_events(run_id, events2)
        
        lines2 = event_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines2) == 2
        
        # Verify content was overwritten, not appended
        event2 = json.loads(lines2[0])
        event3 = json.loads(lines2[1])
        assert event2["event"] == "second"
        assert event3["event"] == "third"
