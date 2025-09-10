"""
Tests for main - CLI args, dry-run behavior, config validation
"""

import pytest
import sys
from unittest.mock import patch, MagicMock
from pathlib import Path
import argparse
import logging

import sys
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.main import parse_arguments, validate_limit, main


class TestArgumentParsing:
    """Test cases for command line argument parsing"""
    
    @pytest.mark.unit
    def test_parse_arguments_defaults(self):
        """Test parse_arguments uses correct default values"""
        with patch('sys.argv', ['main.py']):
            args = parse_arguments()
            
        assert args.confidence is None  # Should use env default
        assert args.dry_run is False
        assert args.limit is None
    
    @pytest.mark.unit
    def test_parse_arguments_confidence_choices(self):
        """Test parse_arguments accepts valid confidence choices (high, medium, low)"""
        # Test single confidence value
        with patch('sys.argv', ['main.py', '--confidence', 'high']):
            args = parse_arguments()
            assert args.confidence == ['high']
        
        # Test multiple confidence values
        with patch('sys.argv', ['main.py', '--confidence', 'high', 'medium']):
            args = parse_arguments()
            assert args.confidence == ['high', 'medium']
        
        # Test invalid confidence should raise SystemExit (argparse error)
        with patch('sys.argv', ['main.py', '--confidence', 'invalid']):
            with pytest.raises(SystemExit):
                parse_arguments()
    
    @pytest.mark.unit
    def test_parse_arguments_dry_run_flag(self):
        """Test parse_arguments handles --dry-run flag"""
        with patch('sys.argv', ['main.py', '--dry-run']):
            args = parse_arguments()
            assert args.dry_run is True
    
    @pytest.mark.unit
    def test_parse_arguments_limit_validation(self):
        """Test parse_arguments validates --limit argument"""
        # Valid limit
        with patch('sys.argv', ['main.py', '--limit', '10']):
            args = parse_arguments()
            assert args.limit == 10
        
        # Invalid limit (zero)
        with patch('sys.argv', ['main.py', '--limit', '0']):
            with pytest.raises(SystemExit):  # argparse error
                parse_arguments()
        
        # Invalid limit (negative)
        with patch('sys.argv', ['main.py', '--limit', '-5']):
            with pytest.raises(SystemExit):  # argparse error
                parse_arguments()
        
        # Invalid limit (non-integer)
        with patch('sys.argv', ['main.py', '--limit', 'abc']):
            with pytest.raises(SystemExit):  # argparse error
                parse_arguments()
    
    @pytest.mark.unit
    def test_validate_limit_function(self):
        """Test validate_limit function directly"""
        # Valid cases
        assert validate_limit('1') == 1
        assert validate_limit('100') == 100
        
        # Invalid cases
        with pytest.raises(argparse.ArgumentTypeError, match="must be greater than 0"):
            validate_limit('0')
            
        with pytest.raises(argparse.ArgumentTypeError, match="must be greater than 0"):
            validate_limit('-1')
            
        with pytest.raises(argparse.ArgumentTypeError, match="must be a positive integer"):
            validate_limit('abc')


class TestMainFunction:
    """Test cases for main function"""
    
    @pytest.mark.unit
    def test_main_dry_run_no_side_effects(self, caplog):
        """Test main function with --dry-run doesn't write files or cause side effects"""
        # Mock Config to avoid real file system access
        with patch('src.main.Config') as mock_config_class, \
             patch('sys.argv', ['main.py', '--dry-run']), \
             caplog.at_level(logging.INFO):
            
            # Setup mock config
            mock_config = MagicMock()
            mock_config.setup_logging.return_value = logging.getLogger('test')
            mock_config.DEFAULT_CONFIDENCE_FILTER = ['high']
            mock_config_class.return_value = mock_config
            
            # Run main function
            main()
            
            # Verify config validation was called with dry_run=True
            mock_config.validate_required_config.assert_called_once_with(dry_run=True)
            
            # Verify logging shows dry-run mode
            assert "DRY-RUN mode" in caplog.text
            assert "no actual processing will occur" in caplog.text
    
    @pytest.mark.unit 
    def test_main_cli_overrides_env_config(self, caplog):
        """Test main function CLI arguments override environment configuration"""
        with patch('src.main.Config') as mock_config_class, \
             patch('sys.argv', ['main.py', '--confidence', 'low', 'medium', '--dry-run']), \
             caplog.at_level(logging.INFO):
            
            # Setup mock config with different defaults
            mock_config = MagicMock()
            mock_config.setup_logging.return_value = logging.getLogger('test')
            mock_config.DEFAULT_CONFIDENCE_FILTER = ['high']  # Default from env
            mock_config_class.return_value = mock_config
            
            # Run main function
            main()
            
            # Verify CLI args override config
            assert "Final confidence filter: ['low', 'medium']" in caplog.text
    
    @pytest.mark.unit
    def test_main_configuration_error_handling(self):
        """Test main function handles configuration errors properly"""
        with patch('src.main.Config') as mock_config_class, \
             patch('sys.argv', ['main.py']):
            
            # Setup mock config to raise validation error
            mock_config = MagicMock()
            mock_config.setup_logging.return_value = logging.getLogger('test')
            mock_config.validate_required_config.side_effect = ValueError("Missing API key")
            mock_config_class.return_value = mock_config
            
            # Should exit with error code 1
            with pytest.raises(SystemExit, match="1"):
                main()
    
    @pytest.mark.unit
    def test_main_keyboard_interrupt_handling(self):
        """Test main function handles keyboard interrupt gracefully"""
        with patch('src.main.Config') as mock_config_class, \
             patch('sys.argv', ['main.py']):
            
            # Setup mock config to raise KeyboardInterrupt during validation
            mock_config = MagicMock()
            mock_config.setup_logging.return_value = logging.getLogger('test')
            mock_config.validate_required_config.side_effect = KeyboardInterrupt()
            mock_config_class.return_value = mock_config
            
            # Should exit with error code 1
            with pytest.raises(SystemExit, match="1"):
                main()
    
    @pytest.mark.unit
    def test_main_normal_mode_validation(self, tmp_path):
        """Test main function validates DB existence in normal mode"""
        with patch('src.main.Config') as mock_config_class, \
             patch('src.main.build_components') as mock_build_components, \
             patch('src.main.ProcessScheduler') as mock_scheduler_class, \
             patch('sys.argv', ['main.py']):  # No --dry-run flag
            
            mock_config = MagicMock()
            mock_config.setup_logging.return_value = logging.getLogger('test')
            mock_config.DEFAULT_CONFIDENCE_FILTER = ['high']
            mock_config.DEFAULT_RESULT_FILTER = ['relevant']  
            mock_config.DEFAULT_PROJECT = 'test'
            mock_config_class.return_value = mock_config
            
            # Mock components and scheduler
            mock_components = {'sqlite_reader': MagicMock(), 'web_crawler': MagicMock()}
            mock_build_components.return_value = mock_components
            mock_scheduler = MagicMock()
            mock_scheduler.process_batch.return_value = {'success_count': 1}
            mock_scheduler_class.return_value = mock_scheduler
            
            # Run main function
            main()
            
            # Verify config validation was called with dry_run=False
            mock_config.validate_required_config.assert_called_once_with(dry_run=False)
            
            # Verify components were built and scheduler was used
            mock_build_components.assert_called_once_with(mock_config)
            mock_scheduler_class.assert_called_once()
            mock_scheduler.process_batch.assert_called_once()
