"""
Tests for EventStorage - Epic 7 JSONL event logging
Tests file paths, formats, rotation, and truncation
"""

import json
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, Mock

import pytest

from src.storage.event_storage import EventStorage
from src.analytics.events import EventType, EventLevel, EventCategory
from src.config import Config


class TestEventStorage:
    """Test suite for EventStorage JSONL logging"""
    
    @pytest.fixture
    def temp_logs_dir(self):
        """Create temporary logs directory for testing"""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def mock_config(self):
        """Mock config with event logging enabled"""
        config = Mock(spec=Config)
        config.ENABLE_EVENT_LOGGING = True
        config.LOGS_DIR = "test_logs"
        return config
    
    def test_init_creates_logs_directory(self, temp_logs_dir):
        """Test that EventStorage creates logs directory"""
        logs_path = temp_logs_dir / "event_logs"
        
        event_storage = EventStorage(logs_dir=str(logs_path))
        
        assert logs_path.exists()
        assert logs_path.is_dir()
    
    def test_log_event_disabled(self, temp_logs_dir):
        """Test that logging is no-op when ENABLE_EVENT_LOGGING is False"""
        config = Mock(spec=Config)
        config.ENABLE_EVENT_LOGGING = False
        
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=config)
        
        # This should be a no-op
        event_storage.log_event(
            event_type="process_started",
            article_id=123,
            context={"url": "https://example.com"},
            run_id="test-run"
        )
        
        # No files should be created
        log_files = list(temp_logs_dir.rglob("*.jsonl"))
        assert len(log_files) == 0
    
    def test_log_event_creates_category_directory(self, temp_logs_dir, mock_config):
        """Test that event logging creates category-specific directories"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Log a system event
        event_storage.log_event(
            event_type="process_started",
            article_id=123,
            context={"url": "https://example.com"},
            category="system",
            run_id="test-run"
        )
        
        # Should create system directory
        system_dir = temp_logs_dir / "system"
        assert system_dir.exists()
        assert system_dir.is_dir()
    
    @patch('src.storage.event_storage.datetime')
    def test_log_event_daily_file_rotation(self, mock_datetime, temp_logs_dir, mock_config):
        """Test that events are written to daily rotated files"""
        # Mock a specific date
        mock_date = datetime(2024, 1, 15, 10, 30, 0)
        mock_datetime.now.return_value = mock_date
        
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        event_storage.log_event(
            event_type="process_started",
            article_id=123,
            context={"url": "https://example.com"},
            category="system",
            run_id="test-run"
        )
        
        # Check that the correct daily file was created
        expected_file = temp_logs_dir / "system" / "events-2024-01-15.jsonl"
        assert expected_file.exists()
    
    def test_log_event_jsonl_format(self, temp_logs_dir, mock_config):
        """Test that events are written in proper JSONL format"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        test_context = {
            "url": "https://example.com", 
            "title": "Test Article"
        }
        
        event_storage.log_event(
            event_type="process_started",
            article_id=456,
            context=test_context,
            category="system",
            run_id="test-run-123",
            batch_id="batch-456",
            level="info"
        )
        
        # Find the created JSONL file
        log_files = list(temp_logs_dir.rglob("*.jsonl"))
        assert len(log_files) == 1
        
        log_file = log_files[0]
        
        # Read and parse the JSONL content
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # Should be valid JSON
        event_data = json.loads(content)
        
        # Verify event structure
        assert event_data['type'] == 'process_started'
        assert event_data['article_id'] == 456
        assert event_data['run_id'] == 'test-run-123'
        assert event_data['batch_id'] == 'batch-456'
        assert event_data['level'] == 'info'
        assert event_data['ctx'] == test_context
        assert 'ts_iso' in event_data
        
        # Timestamp should be valid ISO format
        datetime.fromisoformat(event_data['ts_iso'])
    
    def test_log_event_multiple_events_same_file(self, temp_logs_dir, mock_config):
        """Test that multiple events on same day append to same file"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Log two events
        event_storage.log_event(
            event_type="process_started",
            article_id=1,
            context={"url": "https://example1.com"},
            category="system",
            run_id="test-run"
        )
        
        event_storage.log_event(
            event_type="process_completed", 
            article_id=1,
            context={"success": True},
            category="system", 
            run_id="test-run"
        )
        
        # Should have one file with two lines
        log_files = list(temp_logs_dir.rglob("*.jsonl"))
        assert len(log_files) == 1
        
        with open(log_files[0], 'r', encoding='utf-8') as f:
            lines = f.read().strip().split('\n')
        
        assert len(lines) == 2
        
        # Both should be valid JSON
        event1 = json.loads(lines[0])
        event2 = json.loads(lines[1])
        
        assert event1['type'] == 'process_started'
        assert event2['type'] == 'process_completed'
    
    def test_log_event_different_categories(self, temp_logs_dir, mock_config):
        """Test that different categories create separate directories and files"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Log to different categories
        event_storage.log_event(
            event_type="crawl_success",
            article_id=123,
            context={"url": "https://example.com"},
            category="crawl",
            run_id="test-run"
        )
        
        event_storage.log_event(
            event_type="llm_success",
            article_id=123,  
            context={"model": "gpt-4"},
            category="llm",
            run_id="test-run"
        )
        
        # Should create separate category directories
        crawl_dir = temp_logs_dir / "crawl"
        llm_dir = temp_logs_dir / "llm"
        
        assert crawl_dir.exists()
        assert llm_dir.exists()
        
        # Each should have its own log file
        crawl_files = list(crawl_dir.glob("*.jsonl"))
        llm_files = list(llm_dir.glob("*.jsonl"))
        
        assert len(crawl_files) == 1
        assert len(llm_files) == 1
    
    def test_context_truncation(self, temp_logs_dir, mock_config):
        """Test that large context gets truncated to prevent log explosion"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Create a very large context (over 2KB)
        large_context = {
            "large_data": "x" * 3000,  # 3KB of data  
            "url": "https://example.com"
        }
        
        event_storage.log_event(
            event_type="process_started",
            article_id=123,
            context=large_context,
            category="system",
            run_id="test-run"
        )
        
        # Read the logged event
        log_files = list(temp_logs_dir.rglob("*.jsonl"))
        assert len(log_files) == 1
        
        with open(log_files[0], 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # File should be smaller than original context
        assert len(content) < 3000  # Should be truncated
        
        # Should still be valid JSON
        event_data = json.loads(content)
        assert event_data['type'] == 'process_started'
    
    def test_convenience_methods(self, temp_logs_dir, mock_config):
        """Test convenience methods for different event types"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Test process_started convenience method
        event_storage.log_process_started(
            article_id=123,
            url="https://example.com",
            title="Test Article",
            run_id="test-run",
            batch_id="test-batch"
        )
        
        # Test process_completed convenience method  
        event_storage.log_process_completed(
            article_id=123,
            unit_processing_time=15.5,
            success=True,
            run_id="test-run",
            batch_id="test-batch"
        )
        
        # Should have created system category logs
        system_files = list((temp_logs_dir / "system").glob("*.jsonl"))
        assert len(system_files) == 1
        
        # Should have two events
        with open(system_files[0], 'r', encoding='utf-8') as f:
            lines = f.read().strip().split('\n')
        
        assert len(lines) == 2
        
        event1 = json.loads(lines[0])
        event2 = json.loads(lines[1])
        
        assert event1['type'] == 'process_started'
        assert event1['ctx']['url'] == 'https://example.com'
        assert event1['ctx']['title'] == 'Test Article'
        
        assert event2['type'] == 'process_completed'
        assert event2['ctx']['unit_processing_time'] == 15.5
        assert event2['ctx']['success'] is True
    
    def test_file_write_error_handling(self, temp_logs_dir, mock_config):
        """Test that file write errors are handled gracefully"""
        event_storage = EventStorage(logs_dir=str(temp_logs_dir), config=mock_config)
        
        # Mock open to raise an OSError
        with patch('builtins.open', side_effect=OSError("Disk full")):
            # This should not raise an exception
            event_storage.log_event(
                event_type="process_started",
                article_id=123,
                context={"url": "https://example.com"},
                category="system",
                run_id="test-run"
            )
            
        # No exception should be raised, logging should continue working
        # This is tested by the fact that the method returns normally