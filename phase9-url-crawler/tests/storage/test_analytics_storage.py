"""
Tests for AnalyticsStorage - Epic 7 JSON report generation
Tests daily reports, error analysis, and metrics calculation
"""

import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from src.storage.analytics_storage import AnalyticsStorage
from src.storage.progress_storage import ProgressStorage
from src.storage.event_storage import EventStorage
from src.config import Config


class TestAnalyticsStorage:
    """Test suite for AnalyticsStorage JSON reporting"""
    
    @pytest.fixture
    def temp_analytics_dir(self):
        """Create temporary analytics directory for testing"""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture  
    def mock_config(self, temp_analytics_dir):
        """Mock config with temporary analytics directory"""
        config = Mock(spec=Config)
        config.ANALYTICS_DIR = str(temp_analytics_dir)
        config.LLM_PROVIDER = "openai"
        config.LLM_MODEL = "gpt-4"
        config.CRAWL_TIMEOUT = 30
        config.CRAWL_RETRIES = 3
        config.ENABLE_EVENT_LOGGING = True
        config.REPORT_GENERATION = "manual"
        config.LOG_LEVEL = "INFO"
        return config
    
    @pytest.fixture
    def mock_progress_storage(self):
        """Mock ProgressStorage with sample statistics"""
        storage = Mock(spec=ProgressStorage)
        storage.get_stats.return_value = {
            'total_articles': 100,
            'processed_count': 85,
            'success_count': 80,
            'failed_count': 5,
            'processing_count': 2,
            'pending_count': 13,
            'success_rate': 94.12,
            'processed_rate': 85.0,
            'avg_processing_seconds': 12.5,
            'completed_articles': 85,
            'total_input_tokens': 50000,
            'total_output_tokens': 25000,
            'total_tokens': 75000,
            'avg_input_tokens': 625.0,
            'avg_output_tokens': 312.5,
            'estimated_cost_usd': 0.075
        }
        return storage
    
    @pytest.fixture
    def mock_event_storage(self, temp_analytics_dir):
        """Mock EventStorage with sample event logs"""
        storage = Mock(spec=EventStorage)
        storage.logs_dir = temp_analytics_dir / "logs"
        return storage
    
    def test_init_creates_analytics_directory(self, temp_analytics_dir):
        """Test that AnalyticsStorage creates analytics directory"""
        analytics_dir = temp_analytics_dir / "reports"
        
        analytics_storage = AnalyticsStorage(analytics_dir=str(analytics_dir))
        
        assert analytics_dir.exists()
        assert analytics_dir.is_dir()
    
    def test_generate_daily_report_structure(self, temp_analytics_dir, mock_config, 
                                           mock_progress_storage, mock_event_storage):
        """Test that daily report generates correct JSON structure"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir), 
                                           config=mock_config)
        
        # Mock the error analysis method to return sample errors
        analytics_storage._analyze_errors_from_events = Mock(return_value={
            'NETWORK_ERROR': 3,
            'TIMEOUT_ERROR': 2,
            'PARSE_ERROR': 1
        })
        
        test_date = "2024-01-15"
        
        report_path = analytics_storage.generate_daily_report(
            date=test_date,
            progress_storage=mock_progress_storage,
            event_storage=mock_event_storage
        )
        
        # Verify report file was created
        assert Path(report_path).exists()
        assert report_path.endswith(f"report_{test_date}.json")
        
        # Load and verify report structure
        with open(report_path, 'r', encoding='utf-8') as f:
            report = json.load(f)
        
        # Verify top-level structure
        required_sections = ['date', 'generated_at', 'stats', 'error_summary', 
                           'performance_metrics', 'token_usage', 'system_info']
        for section in required_sections:
            assert section in report
        
        # Verify date matches
        assert report['date'] == test_date
        
        # Verify stats section
        stats = report['stats']
        assert stats['total_articles'] == 100
        assert stats['success_count'] == 80
        assert stats['failed_count'] == 5
        assert stats['success_rate'] == 94.12
        
        # Verify error summary
        error_summary = report['error_summary']
        assert error_summary['NETWORK_ERROR'] == 3
        assert error_summary['TIMEOUT_ERROR'] == 2
        assert error_summary['PARSE_ERROR'] == 1
        
        # Verify performance metrics
        performance = report['performance_metrics']
        assert performance['avg_processing_time'] == 12.5
        assert performance['total_processed'] == 85
        assert performance['success_rate_percent'] == 94.12
        
        # Verify token usage
        tokens = report['token_usage']
        assert tokens['total_input_tokens'] == 50000
        assert tokens['total_output_tokens'] == 25000
        assert tokens['estimated_cost_usd'] == 0.075
        
        # Verify system info
        system = report['system_info']
        assert system['generator'] == 'Phase9 Analytics'
        assert system['version'] == 'Epic7'
        assert 'config_snapshot' in system
    
    def test_save_daily_report(self, temp_analytics_dir, mock_config):
        """Test saving report data to JSON file"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        test_date = "2024-01-15"
        sample_data = {
            "date": test_date,
            "generated_at": "2024-01-15T10:30:00",
            "stats": {"total_articles": 50},
            "test_data": "sample"
        }
        
        saved_path = analytics_storage.save_daily_report(test_date, sample_data)
        
        # Verify file was created with correct name
        expected_path = temp_analytics_dir / f"report_{test_date}.json"
        assert saved_path == str(expected_path)
        assert expected_path.exists()
        
        # Verify content was saved correctly
        with open(expected_path, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)
        
        assert loaded_data == sample_data
    
    def test_analyze_errors_from_events(self, temp_analytics_dir, mock_config):
        """Test error analysis from event logs"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Create mock event storage with logs directory
        event_storage = Mock(spec=EventStorage)
        logs_dir = temp_analytics_dir / "logs"  
        event_storage.logs_dir = logs_dir
        
        # Create sample event log files
        test_date = "2024-01-15"
        
        # System category events
        system_dir = logs_dir / "system"
        system_dir.mkdir(parents=True)
        system_log = system_dir / f"events-{test_date}.jsonl"
        
        # Sample events with failures
        events = [
            {
                "ts_iso": "2024-01-15T10:00:00",
                "type": "process_failed",
                "article_id": 123,
                "level": "error",
                "ctx": {"error_type": "NETWORK_ERROR", "message": "Connection timeout"}
            },
            {
                "ts_iso": "2024-01-15T10:05:00", 
                "type": "crawl_failed",
                "article_id": 124,
                "level": "error",
                "ctx": {"error_type": "TIMEOUT_ERROR", "message": "Request timeout"}
            },
            {
                "ts_iso": "2024-01-15T10:10:00",
                "type": "process_failed", 
                "article_id": 125,
                "level": "error",
                "ctx": {"error_type": "NETWORK_ERROR", "message": "DNS resolution failed"}
            }
        ]
        
        with open(system_log, 'w', encoding='utf-8') as f:
            for event in events:
                f.write(json.dumps(event) + '\n')
        
        # Analyze errors
        error_summary = analytics_storage._analyze_errors_from_events(test_date, event_storage)
        
        # Verify error counts
        assert error_summary['NETWORK_ERROR'] == 2
        assert error_summary['TIMEOUT_ERROR'] == 1
    
    def test_calculate_performance_metrics(self, temp_analytics_dir, mock_config):
        """Test performance metrics calculation"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        sample_stats = {
            'avg_processing_seconds': 15.0,
            'processed_count': 80,
            'success_rate': 95.5,
            'processed_rate': 85.0,
            'completed_articles': 75
        }
        
        metrics = analytics_storage._calculate_performance_metrics(sample_stats, "2024-01-15")
        
        assert metrics['avg_processing_time'] == 15.0
        assert metrics['total_processed'] == 80
        assert metrics['success_rate_percent'] == 95.5
        assert metrics['completion_rate_percent'] == 85.0
        
        # Test throughput calculation (3600 / 15 = 240 articles/hour)
        assert metrics['articles_per_hour'] == 240.0
    
    def test_calculate_throughput(self, temp_analytics_dir, mock_config):
        """Test throughput calculation edge cases"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Normal case
        stats = {'avg_processing_seconds': 10.0}
        throughput = analytics_storage._calculate_throughput(stats)
        assert throughput == 360.0  # 3600/10
        
        # Zero processing time case
        stats = {'avg_processing_seconds': 0.0}
        throughput = analytics_storage._calculate_throughput(stats)
        assert throughput == 0.0
        
        # Missing key case
        stats = {}
        throughput = analytics_storage._calculate_throughput(stats)
        assert throughput == 0.0
    
    def test_get_recent_reports(self, temp_analytics_dir, mock_config):
        """Test getting list of recent report files"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Create recent report files (today, yesterday, day before yesterday)
        with patch('src.storage.analytics_storage.datetime') as mock_datetime:
            base_date = datetime(2024, 1, 15, 10, 0, 0)
            mock_datetime.now.return_value = base_date
            mock_datetime.fromtimestamp = datetime.fromtimestamp  # Keep real fromtimestamp
            
            # Mock the date calculation in get_recent_reports
            def mock_date_calc(days_back):
                return (base_date - timedelta(days=days_back)).strftime('%Y-%m-%d')
                
            expected_dates = []
            for i in range(3):
                date = mock_date_calc(i)
                expected_dates.append(date)
                sample_data = {"date": date, "test": "data"}
                analytics_storage.save_daily_report(date, sample_data)
            
            # Get recent reports
            reports = analytics_storage.get_recent_reports(days=7)
        
        assert len(reports) == 3
        
        # Should be sorted by date in descending order
        dates = [r['date'] for r in reports]
        assert dates == sorted(expected_dates, reverse=True)
        
        # Verify report metadata
        for report in reports:
            assert 'date' in report
            assert 'filepath' in report  
            assert 'size_bytes' in report
            assert 'created_at' in report
            assert 'modified_at' in report
            assert report['size_bytes'] > 0
    
    def test_load_report(self, temp_analytics_dir, mock_config):
        """Test loading existing report"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Save a test report
        test_date = "2024-01-15"
        test_data = {"date": test_date, "stats": {"total": 100}}
        analytics_storage.save_daily_report(test_date, test_data)
        
        # Load the report
        loaded_data = analytics_storage.load_report(test_date)
        
        assert loaded_data == test_data
        
        # Test loading non-existent report
        missing_report = analytics_storage.load_report("2024-12-31")
        assert missing_report is None
    
    def test_cleanup_old_reports(self, temp_analytics_dir, mock_config):
        """Test cleanup of old report files"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Create some test reports
        old_dates = ["2023-01-01", "2023-06-01"]
        recent_dates = ["2024-01-15", "2024-01-16"]
        
        all_dates = old_dates + recent_dates
        for date in all_dates:
            sample_data = {"date": date}
            analytics_storage.save_daily_report(date, sample_data)
        
        # Mock file timestamps to make some files appear old
        for date in old_dates:
            report_file = temp_analytics_dir / f"report_{date}.json"
            # Set modification time to over 30 days ago
            old_timestamp = (datetime.now().timestamp() - (35 * 24 * 3600))
            import os
            os.utime(report_file, (old_timestamp, old_timestamp))
        
        # Cleanup files older than 30 days
        deleted_count = analytics_storage.cleanup_old_reports(keep_days=30)
        
        assert deleted_count == 2
        
        # Verify only old files were deleted
        remaining_files = list(temp_analytics_dir.glob("report_*.json"))
        remaining_dates = [f.stem.replace("report_", "") for f in remaining_files]
        
        assert set(remaining_dates) == set(recent_dates)
        assert all(date not in remaining_dates for date in old_dates)
    
    def test_config_snapshot(self, temp_analytics_dir, mock_config):
        """Test configuration snapshot generation"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        config_snapshot = analytics_storage._get_config_snapshot()
        
        # Verify expected config keys are included
        expected_keys = [
            'llm_provider', 'llm_model', 'crawl_timeout', 'crawl_retries',
            'enable_event_logging', 'report_generation', 'log_level'
        ]
        
        for key in expected_keys:
            assert key in config_snapshot
        
        # Verify values match mock config
        assert config_snapshot['llm_provider'] == 'openai'
        assert config_snapshot['llm_model'] == 'gpt-4'
        assert config_snapshot['crawl_timeout'] == 30
        assert config_snapshot['enable_event_logging'] is True
    
    def test_generate_report_with_today_date(self, temp_analytics_dir, mock_config,
                                           mock_progress_storage, mock_event_storage):
        """Test report generation with default date (today)"""
        analytics_storage = AnalyticsStorage(analytics_dir=str(temp_analytics_dir),
                                           config=mock_config)
        
        # Mock error analysis
        analytics_storage._analyze_errors_from_events = Mock(return_value={})
        
        with patch('src.storage.analytics_storage.datetime') as mock_datetime:
            mock_date = datetime(2024, 1, 20, 14, 30, 0)
            mock_datetime.now.return_value = mock_date
            
            # Generate report without specifying date (should use today)
            report_path = analytics_storage.generate_daily_report(
                progress_storage=mock_progress_storage,
                event_storage=mock_event_storage
            )
            
            # Should use today's date
            assert "report_2024-01-20.json" in report_path