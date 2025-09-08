"""
Tests for config - environment variable parsing, validation, defaults
"""

import pytest
import os
from unittest.mock import patch
from datetime import datetime
from pathlib import Path
import tempfile
import sys
from pathlib import Path

# Ensure repository root is on sys.path for `import src.*`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import Config


class TestConfig:
    """Test cases for Config class"""
    
    @pytest.mark.unit
    def test_default_configuration_values(self):
        """Test Config uses correct default values when environment variables are not set"""
        # Use empty env dict to test defaults
        config = Config(env_dict={})
        
        assert config.DB_PATH == 'data/index.db'
        assert config.OUTPUT_RAW_DIR == 'data/output/raw'
        assert config.OUTPUT_PROCESSED_DIR == 'data/output/processed'
        assert config.LLM_PROVIDER == 'openai'
        assert config.LLM_MODEL == 'gpt-5-mini'
        assert config.CRAWL_TIMEOUT == 30
        assert config.RETRY_INTERVAL == 2
        assert config.MAX_FILE_SIZE == 10485760  # 10MB in bytes
        assert config.LOG_LEVEL == 'INFO'
    
    @pytest.mark.unit
    def test_environment_variable_override(self):
        """Test Config reads environment variables and overrides defaults"""
        test_env = {
            'DB_PATH': '/custom/db/path.db',
            'LLM_PROVIDER': 'anthropic',
            'CRAWL_TIMEOUT': '60',
            'RETRY_INTERVAL': '5',
            'LOG_LEVEL': 'debug'
        }
        config = Config(env_dict=test_env)
        
        assert config.DB_PATH == '/custom/db/path.db'
        assert config.LLM_PROVIDER == 'anthropic'
        assert config.CRAWL_TIMEOUT == 60
        assert config.RETRY_INTERVAL == 5
        assert config.LOG_LEVEL == 'DEBUG'  # Should be uppercased
    
    @pytest.mark.unit
    def test_get_api_key_openai(self):
        """Test Config.get_api_key returns OpenAI key for 'openai' provider"""
        test_env = {'OPENAI_API_KEY': 'sk-test-openai-key'}
        config = Config(env_dict=test_env)
        
        assert config.get_api_key('openai') == 'sk-test-openai-key'
    
    @pytest.mark.unit
    def test_get_api_key_anthropic(self):
        """Test Config.get_api_key returns Anthropic key for 'anthropic' provider"""
        test_env = {'ANTHROPIC_API_KEY': 'sk-ant-test-key'}
        config = Config(env_dict=test_env)
        
        assert config.get_api_key('anthropic') == 'sk-ant-test-key'
    
    @pytest.mark.unit
    def test_get_api_key_invalid_provider(self):
        """Test Config.get_api_key raises ValueError for unsupported provider"""
        config = Config(env_dict={})
        
        with pytest.raises(ValueError, match="Unsupported LLM provider: invalid"):
            config.get_api_key('invalid')
    
    @pytest.mark.unit
    def test_validate_required_config_success(self, tmp_path):
        """Test Config.validate_required_config passes with valid configuration"""
        # Create a temporary database file
        db_path = tmp_path / "test.db"
        db_path.touch()
        
        test_env = {
            'OPENAI_API_KEY': 'sk-test-key',
            'DB_PATH': str(db_path),
            'DEFAULT_RESULT_FILTER': 'relevant'
        }
        config = Config(env_dict=test_env)
        
        # Should not raise any exception
        config.validate_required_config()
    
    @pytest.mark.unit
    def test_validate_required_config_no_api_keys(self, tmp_path):
        """Test Config.validate_required_config raises error when no API keys configured"""
        db_path = tmp_path / "test.db"
        db_path.touch()
        
        test_env = {
            'DB_PATH': str(db_path),
            'DEFAULT_RESULT_FILTER': 'relevant'
        }
        config = Config(env_dict=test_env)
        
        with pytest.raises(ValueError, match="At least one LLM API key must be configured"):
            config.validate_required_config()
    
    @pytest.mark.unit
    def test_validate_required_config_missing_database(self):
        """Test Config.validate_required_config raises error when database file missing"""
        test_env = {
            'OPENAI_API_KEY': 'sk-test-key',
            'DB_PATH': '/nonexistent/path/db.sqlite',
            'DEFAULT_RESULT_FILTER': 'relevant'
        }
        config = Config(env_dict=test_env)
        
        with pytest.raises(ValueError, match="Database not found at"):
            config.validate_required_config()
    
    @pytest.mark.unit
    def test_validate_required_config_no_default_filters(self, tmp_path):
        """Test Config.validate_required_config requires at least one default filter"""
        db_path = tmp_path / "test.db"
        db_path.touch()
        
        test_env = {
            'OPENAI_API_KEY': 'sk-test-key',
            'DB_PATH': str(db_path),
            'DEFAULT_RESULT_FILTER': '',
            'DEFAULT_CONFIDENCE_FILTER': '',
            'DEFAULT_PUBLISHED_FROM': ''
        }
        config = Config(env_dict=test_env)
        
        with pytest.raises(ValueError, match="At least one default filter must be set"):
            config.validate_required_config()
    
    @pytest.mark.unit
    def test_parse_date_filter_valid(self):
        """Test Config.parse_date_filter correctly parses YYYY-MM-DD format"""
        config = Config(env_dict={})
        
        result = config.parse_date_filter('2024-09-08')
        assert result == datetime(2024, 9, 8)
        
        # Test with whitespace
        result = config.parse_date_filter('  2024-01-01  ')
        assert result == datetime(2024, 1, 1)
    
    @pytest.mark.unit
    def test_parse_date_filter_invalid(self):
        """Test Config.parse_date_filter raises ValueError for invalid date format"""
        config = Config(env_dict={})
        
        with pytest.raises(ValueError, match="Invalid date format.*Expected YYYY-MM-DD"):
            config.parse_date_filter('2024/09/08')
        
        with pytest.raises(ValueError, match="Invalid date format.*Expected YYYY-MM-DD"):
            config.parse_date_filter('invalid-date')
    
    @pytest.mark.unit
    def test_parse_date_filter_none(self):
        """Test Config.parse_date_filter returns None for None input"""
        config = Config(env_dict={})
        
        assert config.parse_date_filter(None) is None
        assert config.parse_date_filter('') is None
        assert config.parse_date_filter('  ') is None
    
    @pytest.mark.unit
    def test_integer_environment_variables(self):
        """Test Config correctly parses integer environment variables"""
        test_env = {
            'CRAWL_TIMEOUT': '45',
            'RETRY_INTERVAL': '3',
            'MAX_FILE_SIZE': '20971520',  # 20MB in bytes
            'LLM_MAX_TOKENS': '16000'
        }
        config = Config(env_dict=test_env)
        
        assert config.CRAWL_TIMEOUT == 45
        assert config.RETRY_INTERVAL == 3
        assert config.MAX_FILE_SIZE == 20971520
        assert config.LLM_MAX_TOKENS == 16000
    
    @pytest.mark.unit
    def test_boolean_environment_variables(self):
        """Test Config correctly parses boolean environment variables (CRAWL_JAVASCRIPT)"""
        # Test various true values
        true_values = ['true', 'True', 'TRUE', '1', 'yes', 'YES', 'on', 'ON']
        for value in true_values:
            config = Config(env_dict={'CRAWL_JAVASCRIPT': value})
            assert config.CRAWL_JAVASCRIPT is True, f"Failed for value: {value}"
        
        # Test various false values
        false_values = ['false', 'False', 'FALSE', '0', 'no', 'NO', 'off', 'OFF', '']
        for value in false_values:
            config = Config(env_dict={'CRAWL_JAVASCRIPT': value})
            assert config.CRAWL_JAVASCRIPT is False, f"Failed for value: {value}"
    
    @pytest.mark.unit
    def test_list_environment_variables(self):
        """Test Config correctly parses comma-separated list environment variables"""
        test_env = {
            'DEFAULT_RESULT_FILTER': 'relevant,uncertain',
            'DEFAULT_CONFIDENCE_FILTER': 'high, medium, low'  # With spaces
        }
        config = Config(env_dict=test_env)
        
        assert config.DEFAULT_RESULT_FILTER == ['relevant', 'uncertain']
        assert config.DEFAULT_CONFIDENCE_FILTER == ['high', 'medium', 'low']
        
        # Test empty and whitespace handling
        test_env_with_spaces = {
            'DEFAULT_RESULT_FILTER': 'relevant, , uncertain,  ',  # Empty items and trailing spaces
        }
        config2 = Config(env_dict=test_env_with_spaces)
        assert config2.DEFAULT_RESULT_FILTER == ['relevant', 'uncertain']  # Empty items should be filtered out
    
    @pytest.mark.unit
    def test_config_load_factory_method(self):
        """Test Config.load() factory method creates new instance"""
        config1 = Config.load({'LLM_PROVIDER': 'openai'})
        config2 = Config.load({'LLM_PROVIDER': 'anthropic'})
        
        assert config1.LLM_PROVIDER == 'openai'
        assert config2.LLM_PROVIDER == 'anthropic'
        assert config1 is not config2  # Different instances
    
    @pytest.mark.unit
    def test_config_reload_from_env(self, monkeypatch):
        """Test Config.reload_from_env() updates configuration from current environment"""
        # Start with test env
        config = Config(env_dict={'LLM_PROVIDER': 'openai'})
        assert config.LLM_PROVIDER == 'openai'
        
        # Mock environment change
        monkeypatch.setenv('LLM_PROVIDER', 'anthropic')
        
        # Reload should pick up new value
        config.reload_from_env()
        assert config.LLM_PROVIDER == 'anthropic'
    
    @pytest.mark.unit
    def test_validate_required_config_dry_run_mode(self):
        """Test Config.validate_required_config skips DB check in dry-run mode"""
        test_env = {
            'OPENAI_API_KEY': 'sk-test-key',
            'DB_PATH': '/nonexistent/path/db.sqlite',  # This file doesn't exist
            'DEFAULT_RESULT_FILTER': 'relevant'
        }
        config = Config(env_dict=test_env)
        
        # Should not raise exception in dry-run mode
        config.validate_required_config(dry_run=True)
        
        # Should raise exception in normal mode
        with pytest.raises(ValueError, match="Database not found at"):
            config.validate_required_config(dry_run=False)
    
    
    # Legacy environment variables are not supported in this repository; no test needed.
