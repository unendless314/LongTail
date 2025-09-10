"""
Tests for ProgressStorage - Epic 7 SQLite UPSERT and state management
Tests schema initialization, UPSERT operations, statistics, and resume policy
"""

import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from src.storage.progress_storage import ProgressStorage
from src.config import Config


class TestProgressStorage:
    """Test suite for ProgressStorage SQLite functionality"""
    
    @pytest.fixture
    def temp_db_path(self):
        """Create temporary database file for testing"""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
        
        yield str(temp_path)
        
        # Cleanup
        if temp_path.exists():
            temp_path.unlink()
    
    @pytest.fixture
    def mock_config(self, temp_db_path):
        """Mock config with temporary database path"""
        config = Mock(spec=Config)
        config.PROGRESS_DB_PATH = temp_db_path
        return config
    
    def test_init_creates_database_and_schema(self, temp_db_path):
        """Test that ProgressStorage creates database and schema"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Database file should exist
        assert Path(temp_db_path).exists()
        
        # Check schema was created
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            
            # Check table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='progress'")
            result = cursor.fetchone()
            assert result is not None
            
            # Check indexes exist
            cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
            indexes = [row[0] for row in cursor.fetchall()]
            assert 'idx_status' in indexes
            assert 'idx_updated_at' in indexes
            assert 'idx_run_id' in indexes
    
    def test_save_status_new_record(self, temp_db_path):
        """Test saving status for new article (INSERT)"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        now = datetime.now()
        
        progress_storage.save_status(
            article_id=123,
            status="processing",
            started_at=now,
            run_id="test-run-1"
        )
        
        # Verify record was saved
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM progress WHERE article_id = ?", (123,))
            row = cursor.fetchone()
            
            assert row is not None
            assert row[1] == "processing"  # status
            assert row[2] == now.isoformat()  # started_at
            assert row[7] == 1  # attempts
            assert row[8] == "test-run-1"  # run_id
    
    def test_save_status_update_existing(self, temp_db_path):
        """Test updating existing record (UPSERT)"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # First save
        progress_storage.save_status(
            article_id=123,
            status="processing", 
            run_id="test-run-1"
        )
        
        # Update same article
        completion_time = datetime.now()
        progress_storage.save_status(
            article_id=123,
            status="success",
            completed_at=completion_time,
            input_tokens=500,
            output_tokens=250,
            run_id="test-run-1"
        )
        
        # Should have one record with updated values
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM progress WHERE article_id = ?", (123,))
            rows = cursor.fetchall()
            
            assert len(rows) == 1
            row = rows[0]
            assert row[1] == "success"  # status
            assert row[3] == completion_time.isoformat()  # completed_at
            assert row[5] == 500  # input_tokens
            assert row[6] == 250  # output_tokens
            assert row[7] == 2  # attempts (incremented)
    
    def test_auto_timestamp_management(self, temp_db_path):
        """Test automatic started_at and completed_at timestamp setting"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Save processing status without explicit started_at
        progress_storage.save_status(
            article_id=123,
            status="processing",
            run_id="test-run"
        )
        
        # Verify started_at was set automatically
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT started_at FROM progress WHERE article_id = ?", (123,))
            started_at = cursor.fetchone()[0]
            assert started_at is not None
            # Should be a recent timestamp
            started_datetime = datetime.fromisoformat(started_at)
            assert (datetime.now() - started_datetime).total_seconds() < 5
        
        # Update to success without explicit completed_at  
        progress_storage.save_status(
            article_id=123,
            status="success",
            run_id="test-run"
        )
        
        # Verify completed_at was set automatically
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT completed_at FROM progress WHERE article_id = ?", (123,))
            completed_at = cursor.fetchone()[0]
            assert completed_at is not None
            completed_datetime = datetime.fromisoformat(completed_at)
            assert (datetime.now() - completed_datetime).total_seconds() < 5
    
    def test_get_stats_empty_database(self, temp_db_path):
        """Test getting stats from empty database"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        stats = progress_storage.get_stats()
        
        assert stats['total_articles'] == 0
        assert stats['success_count'] == 0
        assert stats['failed_count'] == 0
        assert stats['processing_count'] == 0
        assert stats['pending_count'] == 0
        assert stats['success_rate'] == 0.0
    
    def test_get_stats_with_data(self, temp_db_path):
        """Test getting comprehensive statistics"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Create test data
        test_data = [
            (1, "success", 100, 50),
            (2, "success", 200, 100),  
            (3, "failed", None, None),
            (4, "processing", None, None),
            (5, "pending", None, None)
        ]
        
        for article_id, status, input_tokens, output_tokens in test_data:
            progress_storage.save_status(
                article_id=article_id,
                status=status,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                run_id="test-run"
            )
        
        stats = progress_storage.get_stats()
        
        # Basic counts
        assert stats['total_articles'] == 5
        assert stats['success_count'] == 2
        assert stats['failed_count'] == 1
        assert stats['processing_count'] == 1
        assert stats['pending_count'] == 1
        assert stats['processed_count'] == 3  # success + failed
        
        # Rates
        assert stats['success_rate'] == 66.67  # 2/3 * 100, rounded to 2 decimals
        assert stats['processed_rate'] == 60.0  # 3/5 * 100
        
        # Token stats
        assert stats['total_input_tokens'] == 300  # 100 + 200
        assert stats['total_output_tokens'] == 150  # 50 + 100
        assert stats['total_tokens'] == 450
        assert stats['avg_input_tokens'] == 150.0  # 300/2
        assert stats['avg_output_tokens'] == 75.0  # 150/2
        
        # Cost estimation (rough)
        expected_cost = (300 * 0.0001 + 150 * 0.0002) / 1000
        assert abs(stats['estimated_cost_usd'] - expected_cost) < 0.001
    
    def test_cleanup_stale_processing_requeue(self, temp_db_path):
        """Test cleanup of stale processing records with requeue policy"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Create some test data including stale processing records
        progress_storage.save_status(article_id=1, status="success", run_id="old-run")
        progress_storage.save_status(article_id=2, status="processing", run_id="old-run")  # Stale
        progress_storage.save_status(article_id=3, status="processing", run_id="old-run")  # Stale 
        progress_storage.save_status(article_id=4, status="pending", run_id="new-run")
        
        # Cleanup with requeue policy
        cleaned_count = progress_storage.cleanup_stale_processing(resume_policy="requeue")
        
        assert cleaned_count == 2
        
        # Verify stale processing records were requeued as pending
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT status FROM progress WHERE article_id IN (2, 3)")
            statuses = [row[0] for row in cursor.fetchall()]
            assert all(status == "pending" for status in statuses)
    
    def test_cleanup_stale_processing_keep(self, temp_db_path):
        """Test cleanup with keep policy (no-op)"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        progress_storage.save_status(article_id=1, status="processing", run_id="test-run")
        
        # Cleanup with keep policy should be no-op
        cleaned_count = progress_storage.cleanup_stale_processing(resume_policy="keep")
        
        assert cleaned_count == 0
        
        # Status should remain unchanged
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT status FROM progress WHERE article_id = 1")
            status = cursor.fetchone()[0]
            assert status == "processing"
    
    def test_get_pending_articles(self, temp_db_path):
        """Test getting list of pending article IDs"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Create test data
        progress_storage.save_status(article_id=1, status="success", run_id="test")
        progress_storage.save_status(article_id=2, status="pending", run_id="test")
        progress_storage.save_status(article_id=3, status="pending", run_id="test") 
        progress_storage.save_status(article_id=4, status="failed", run_id="test")
        progress_storage.save_status(article_id=5, status="pending", run_id="test")
        
        # Get all pending
        pending = progress_storage.get_pending_articles()
        assert set(pending) == {2, 3, 5}
        
        # Get with limit
        pending_limited = progress_storage.get_pending_articles(limit=2)
        assert len(pending_limited) == 2
        assert all(id in [2, 3, 5] for id in pending_limited)
    
    def test_get_status(self, temp_db_path):
        """Test getting individual article status"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Non-existent article
        status = progress_storage.get_status(999)
        assert status is None
        
        # Existing article
        progress_storage.save_status(
            article_id=123,
            status="success", 
            input_tokens=500,
            output_tokens=250,
            run_id="test-run"
        )
        
        status = progress_storage.get_status(123)
        assert status is not None
        assert status['article_id'] == 123
        assert status['status'] == 'success'
        assert status['input_tokens'] == 500
        assert status['output_tokens'] == 250
        assert status['run_id'] == 'test-run'
    
    def test_upsert_fallback_older_sqlite(self, temp_db_path):
        """Test UPSERT fallback for older SQLite versions"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Mock the modern UPSERT to fail, forcing fallback
        with patch.object(progress_storage, '_get_connection') as mock_conn_mgr:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_conn.cursor.return_value = mock_cursor
            mock_conn_mgr.return_value.__enter__.return_value = mock_conn
            
            # First call (SELECT) returns None (new record)
            # Second call (INSERT with ON CONFLICT) raises OperationalError
            # Third call (INSERT OR REPLACE) succeeds
            mock_cursor.fetchone.return_value = None
            mock_cursor.execute.side_effect = [
                None,  # SELECT call
                sqlite3.OperationalError("syntax error"),  # Modern UPSERT fails
                None   # Fallback INSERT OR REPLACE succeeds
            ]
            
            # Should not raise exception
            progress_storage.save_status(
                article_id=123,
                status="processing",
                run_id="test-run"
            )
            
            # Verify fallback was called
            assert mock_cursor.execute.call_count == 3
            
            # Third call should be the fallback INSERT OR REPLACE
            fallback_call = mock_cursor.execute.call_args_list[2]
            assert "INSERT OR REPLACE" in fallback_call[0][0]
    
    def test_processing_time_statistics(self, temp_db_path):
        """Test processing time statistics calculation"""
        progress_storage = ProgressStorage(storage_path=temp_db_path)
        
        # Create records with processing times
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Article 1: 10 second processing time
        progress_storage.save_status(
            article_id=1,
            status="success",
            started_at=base_time,
            completed_at=base_time.replace(second=10),
            run_id="test"
        )
        
        # Article 2: 20 second processing time
        progress_storage.save_status(
            article_id=2, 
            status="success",
            started_at=base_time.replace(minute=5),
            completed_at=base_time.replace(minute=5, second=20),
            run_id="test"
        )
        
        stats = progress_storage.get_stats()
        
        # Average should be 15 seconds
        assert stats['avg_processing_seconds'] == 15.0
        assert stats['completed_articles'] == 2