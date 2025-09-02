"""
Tests for utils/event_logger.py
"""
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from src.phase6.utils.event_logger import (
    EventLogger,
    step_logger,
    log_batch_start,
    log_batch_progress,
    log_file_output,
    log_cost_summary
)


def test_event_logger_basic_logging():
    """Test basic event logging functionality."""
    with tempfile.TemporaryDirectory() as temp_dir:
        logger = EventLogger("test-run-123", "step1", logs_root=temp_dir)
        
        # Log a basic event
        logger.log_event("test_event", message="Test message")
        
        # Check event was recorded
        assert len(logger.events) == 1
        event = logger.events[0]
        assert event["run_id"] == "test-run-123"
        assert event["step"] == "step1"
        assert event["event"] == "test_event"
        assert event["level"] == "info"
        assert event["message"] == "Test message"
        assert "ts" in event


def test_event_logger_complex_event():
    """Test logging complex events with all optional fields."""
    with tempfile.TemporaryDirectory() as temp_dir:
        logger = EventLogger("test-run-456", "step2", logs_root=temp_dir)
        
        logger.log_event(
            "crawl_result",
            level="warn",
            message="Crawl completed with warnings",
            counts={"processed": 100, "succeeded": 95, "failed": 5},
            durations_ms={"step_total": 30000, "avg_crawl": 300},
            cost={"tokens_in": 1000, "tokens_out": 500, "cost_usd": 0.05},
            file={"output_path": "data/output/step2.jsonl"},
            custom_field="custom_value"
        )
        
        event = logger.events[0]
        assert event["level"] == "warn"
        assert event["counts"]["processed"] == 100
        assert event["durations_ms"]["step_total"] == 30000
        assert event["cost"]["cost_usd"] == 0.05
        assert event["file"]["output_path"] == "data/output/step2.jsonl"
        assert event["custom_field"] == "custom_value"


def test_event_logger_flush():
    """Test flushing events to JSONL file."""
    with tempfile.TemporaryDirectory() as temp_dir:
        logger = EventLogger("test-run-789", "step3", logs_root=temp_dir)
        
        # Log multiple events
        logger.log_event("event1", message="First event")
        logger.log_event("event2", message="Second event")
        
        # Flush to file
        logger.flush_events()
        
        # Check file was created and has correct content
        events_file = Path(temp_dir) / "test-run-789.events.jsonl"
        assert events_file.exists()
        
        lines = events_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        
        event1 = json.loads(lines[0])
        event2 = json.loads(lines[1])
        
        assert event1["event"] == "event1"
        assert event2["event"] == "event2"
        
        # Events should be cleared after flush
        assert len(logger.events) == 0


def test_event_logger_context_manager():
    """Test EventLogger as context manager."""
    with tempfile.TemporaryDirectory() as temp_dir:
        with EventLogger("test-run-ctx", "step1", logs_root=temp_dir) as logger:
            logger.log_event("inside_context", message="Inside context")
        
        # Events should be automatically flushed
        events_file = Path(temp_dir) / "test-run-ctx.events.jsonl"
        assert events_file.exists()
        
        lines = events_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 1
        
        event = json.loads(lines[0])
        assert event["event"] == "inside_context"


def test_event_logger_context_manager_with_exception():
    """Test EventLogger handles exceptions in context manager."""
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            with EventLogger("test-run-exc", "step2", logs_root=temp_dir) as logger:
                logger.log_event("before_error", message="Before error")
                raise ValueError("Test error")
        except ValueError:
            pass
        
        # Should log error and flush events
        events_file = Path(temp_dir) / "test-run-exc.events.jsonl"
        lines = events_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 2
        
        error_event = json.loads(lines[1])
        assert error_event["event"] == "step_error"
        assert error_event["level"] == "error"
        assert "Test error" in error_event["message"]


def test_step_logger_context_manager():
    """Test step_logger convenience function."""
    with tempfile.TemporaryDirectory() as temp_dir:
        with step_logger("test-step-ctx", "step2", logs_root=temp_dir) as logger:
            logger.log_event("processing", message="Processing data")
        
        # Should have step_start, processing, and step_complete events
        events_file = Path(temp_dir) / "test-step-ctx.events.jsonl"
        lines = events_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 3
        
        start_event = json.loads(lines[0])
        process_event = json.loads(lines[1])
        complete_event = json.loads(lines[2])
        
        assert start_event["event"] == "step_start"
        assert process_event["event"] == "processing"
        assert complete_event["event"] == "step_complete"
        assert "step_total" in complete_event["durations_ms"]


def test_convenience_functions():
    """Test convenience logging functions."""
    with tempfile.TemporaryDirectory() as temp_dir:
        logger = EventLogger("test-convenience", "step1", logs_root=temp_dir)
        
        # Test each convenience function
        log_batch_start(logger, 50)
        log_batch_progress(logger, 25, 20, 3, 2)
        log_file_output(logger, "output/test.jsonl", 100)
        log_cost_summary(logger, 1000, 500, 0.15)
        
        assert len(logger.events) == 4
        
        # Check batch_start event
        batch_start = logger.events[0]
        assert batch_start["event"] == "batch_start"
        assert batch_start["counts"]["batch_size"] == 50
        
        # Check batch_progress event
        batch_progress = logger.events[1]
        assert batch_progress["event"] == "batch_progress"
        assert batch_progress["counts"]["processed"] == 25
        assert batch_progress["counts"]["succeeded"] == 20
        assert batch_progress["counts"]["failed"] == 3
        assert batch_progress["counts"]["skipped"] == 2
        
        # Check file_output event
        file_output = logger.events[2]
        assert file_output["event"] == "file_written"
        assert file_output["counts"]["records"] == 100
        assert file_output["file"]["output_path"] == "output/test.jsonl"
        
        # Check cost_summary event
        cost_event = logger.events[3]
        assert cost_event["event"] == "cost_update"
        assert cost_event["cost"]["tokens_in"] == 1000
        assert cost_event["cost"]["cost_usd"] == 0.15


def test_logs_directory_creation():
    """Test that logs directory is created automatically."""
    with tempfile.TemporaryDirectory() as temp_dir:
        logs_path = Path(temp_dir) / "nested" / "logs"
        logger = EventLogger("test-mkdir", "step1", logs_root=str(logs_path))
        
        # Directory should be created during initialization
        assert logs_path.exists()
        assert logger.events_file == logs_path / "test-mkdir.events.jsonl"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])