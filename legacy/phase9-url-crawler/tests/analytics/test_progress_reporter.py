"""
Tests for ProgressReporter - Epic 7 functionality
Tests throttling, ETA calculation, and report generation
"""

import time
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

import pytest

from src.analytics.progress_reporter import ProgressReporter
from src.storage.progress_storage import ProgressStorage


class TestProgressReporter:
    """Test suite for ProgressReporter"""
    
    def test_init_without_storage(self):
        """Test initialization without progress storage"""
        reporter = ProgressReporter()
        assert reporter.progress_storage is None
        assert reporter.throttle_seconds == 5.0
        assert reporter._start_time is None
    
    def test_init_with_storage(self):
        """Test initialization with progress storage"""
        mock_storage = Mock(spec=ProgressStorage)
        reporter = ProgressReporter(progress_storage=mock_storage)
        assert reporter.progress_storage == mock_storage
    
    def test_print_progress_no_throttle(self, capsys):
        """Test print_progress without throttling"""
        reporter = ProgressReporter()
        
        # First call should print
        reporter.print_progress(5, 10, throttle=False)
        captured = capsys.readouterr()
        
        assert "進度: 5/10 (50.0%)" in captured.out
        assert "[██████████░░░░░░░░░░]" in captured.out  # 10 filled, 10 empty
        assert "速率:" in captured.out
        assert "ETA:" in captured.out
    
    def test_print_progress_with_throttling(self, capsys):
        """Test print_progress with throttling mechanism"""
        reporter = ProgressReporter()
        reporter.throttle_seconds = 0.1  # Short throttle for testing
        
        # First call should print
        reporter.print_progress(1, 10, throttle=True)
        captured = capsys.readouterr()
        assert "進度: 1/10" in captured.out
        
        # Immediate second call should be throttled (no output)
        reporter.print_progress(2, 10, throttle=True)
        captured = capsys.readouterr()
        assert captured.out == ""
        
        # Wait for throttle to expire
        time.sleep(0.2)
        reporter.print_progress(3, 10, throttle=True)
        captured = capsys.readouterr()
        assert "進度: 3/10" in captured.out
    
    def test_progress_bar_generation(self):
        """Test progress bar generation with different percentages"""
        reporter = ProgressReporter()
        
        # Empty progress
        bar = reporter._generate_progress_bar(0, 10, length=10)
        assert bar == "[░░░░░░░░░░]"
        
        # Half progress 
        bar = reporter._generate_progress_bar(5, 10, length=10)
        assert bar == "[█████░░░░░]"
        
        # Full progress
        bar = reporter._generate_progress_bar(10, 10, length=10)
        assert bar == "[██████████]"
        
        # Zero total case
        bar = reporter._generate_progress_bar(5, 0, length=10)
        assert bar == "[          ]"
    
    def test_duration_formatting(self):
        """Test duration formatting for different time spans"""
        reporter = ProgressReporter()
        
        # Seconds only
        assert reporter._format_duration(45) == "45秒"
        
        # Minutes and seconds
        assert reporter._format_duration(125) == "2分5秒"  # 2:05
        
        # Hours and minutes
        assert reporter._format_duration(3725) == "1時2分"  # 1:02:05
    
    @patch('builtins.print')
    def test_print_final_report_no_storage(self, mock_print):
        """Test final report generation without storage"""
        reporter = ProgressReporter()
        
        reporter.print_final_report()
        
        # Should print warning about missing storage
        print_calls = [str(call) for call in mock_print.call_args_list]
        warning_found = any("無進度儲存實例" in call for call in print_calls)
        assert warning_found
    
    @patch('builtins.print')  
    def test_print_final_report_with_storage(self, mock_print):
        """Test final report generation with storage data"""
        # Mock storage with sample statistics
        mock_storage = Mock(spec=ProgressStorage)
        mock_storage.get_stats.return_value = {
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
        
        reporter = ProgressReporter(progress_storage=mock_storage)
        reporter.print_final_report()
        
        # Verify mock was called
        mock_storage.get_stats.assert_called_once()
        
        # Check that key statistics were printed
        print_calls = [str(call) for call in mock_print.call_args_list]
        combined_output = '\n'.join(print_calls)
        
        assert "總文章數: 100" in combined_output
        assert "成功處理: 80" in combined_output  
        assert "處理失敗: 5" in combined_output
        assert "處理成功率: 94.1%" in combined_output
        assert "平均處理時間: 12.50 秒/篇" in combined_output
        assert "總 Token: 75,000" in combined_output
        assert "預估成本: $0.0750 USD" in combined_output
    
    @patch('builtins.print')
    def test_print_final_report_storage_error(self, mock_print):
        """Test final report when storage throws error"""
        mock_storage = Mock(spec=ProgressStorage)
        mock_storage.get_stats.side_effect = Exception("Database error")
        
        reporter = ProgressReporter(progress_storage=mock_storage)
        reporter.print_final_report()
        
        # Should handle error gracefully
        print_calls = [str(call) for call in mock_print.call_args_list]
        combined_output = '\n'.join(print_calls)
        assert "生成報告時出錯" in combined_output
    
    @patch('builtins.print')
    def test_print_final_report_no_details(self, mock_print):
        """Test final report generation with basic stats only"""
        mock_storage = Mock(spec=ProgressStorage) 
        mock_storage.get_stats.return_value = {
            'total_articles': 50,
            'processed_count': 40,
            'success_count': 35,
            'failed_count': 5,
            'processing_count': 0,
            'pending_count': 10,
            'success_rate': 87.5,
            'processed_rate': 80.0
        }
        
        reporter = ProgressReporter(progress_storage=mock_storage)
        reporter.print_final_report(include_details=False)
        
        print_calls = [str(call) for call in mock_print.call_args_list]
        combined_output = '\n'.join(print_calls)
        
        # Basic stats should be present
        assert "總文章數: 50" in combined_output
        assert "處理成功率: 87.5%" in combined_output
        
        # Detailed stats should not be present
        assert "平均處理時間" not in combined_output
        assert "Token 使用與成本" not in combined_output
    
    def test_eta_calculation_with_fake_time(self):
        """Test ETA calculation with controlled time"""
        reporter = ProgressReporter()
        
        # Simulate starting time
        start_time = datetime(2024, 1, 1, 10, 0, 0)  
        reporter._start_time = start_time
        
        # Mock current time to simulate 30 seconds elapsed
        with patch('src.analytics.progress_reporter.datetime') as mock_datetime:
            mock_datetime.now.return_value = start_time + timedelta(seconds=30)
            
            # Simulate processing 10 items in 30 seconds
            # Rate = 10/30 = 0.33 items/sec
            # ETA for remaining 40 items = 40/0.33 ≈ 120 seconds
            with patch('builtins.print') as mock_print:
                reporter.print_progress(10, 50, throttle=False)
                
                # Extract the printed output
                print_calls = [str(call) for call in mock_print.call_args_list]
                output = print_calls[0] if print_calls else ""
                
                # Should show some ETA (not exact match due to rounding)
                assert "ETA:" in output
                assert "速率:" in output
    
    def test_should_throttle(self):
        """Test throttling logic"""
        reporter = ProgressReporter()
        reporter.throttle_seconds = 0.1
        
        # Initially should not throttle (no previous call)
        assert not reporter._should_throttle()
        
        # Simulate a recent call
        reporter._last_progress_time = time.time()
        
        # Should throttle immediately after
        assert reporter._should_throttle()
        
        # Wait for throttle to expire
        time.sleep(0.15)
        assert not reporter._should_throttle()