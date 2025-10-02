"""
Unit tests for configuration loading
Tests load_config() and validate_config()
"""

import pytest
import yaml
from pathlib import Path
from lib.config import load_config, validate_config


@pytest.fixture
def valid_config_file(tmp_path):
    """Create a valid config.yaml for testing"""
    config_content = """
channels:
  - username: "@test_channel1"
    limit: 50
  - username: "@test_channel2"
  - "@test_channel3"

settings:
  default_fetch_limit: 100
  log_level: INFO
  db_path: data/telegram.db
"""
    config_file = tmp_path / "test_config.yaml"
    config_file.write_text(config_content)
    return str(config_file)


def test_load_config_valid(valid_config_file, monkeypatch):
    """Test loading valid configuration"""
    # Mock environment variables
    monkeypatch.setenv('TELEGRAM_API_ID', '12345678')
    monkeypatch.setenv('TELEGRAM_API_HASH', 'abcdef1234567890')
    monkeypatch.setenv('TELEGRAM_PHONE', '+886912345678')

    config = load_config(valid_config_file)

    # Verify API credentials
    assert config['api_id'] == 12345678
    assert config['api_hash'] == 'abcdef1234567890'
    assert config['phone'] == '+886912345678'

    # Verify channels are normalized to dict format
    assert len(config['channels']) == 3
    assert all(isinstance(ch, dict) for ch in config['channels'])
    assert all('username' in ch for ch in config['channels'])
    assert all('limit' in ch for ch in config['channels'])

    # Verify per-channel limits
    assert config['channels'][0]['limit'] == 50  # Custom limit
    assert config['channels'][1]['limit'] == 100  # Default limit
    assert config['channels'][2]['limit'] == 100  # Default limit (plain string format)

    # Verify settings
    assert config['settings']['default_fetch_limit'] == 100


def test_load_config_missing_env_vars(valid_config_file, monkeypatch):
    """Test handling of missing environment variables"""
    # Mock load_dotenv to do nothing
    import lib.config
    monkeypatch.setattr(lib.config, 'load_dotenv', lambda: None)

    # Clear environment variables
    monkeypatch.delenv('TELEGRAM_API_ID', raising=False)
    monkeypatch.delenv('TELEGRAM_API_HASH', raising=False)
    monkeypatch.delenv('TELEGRAM_PHONE', raising=False)

    with pytest.raises(ValueError, match="Missing required environment variables"):
        load_config(valid_config_file)


def test_load_config_missing_file():
    """Test handling of missing config file"""
    with pytest.raises(FileNotFoundError):
        load_config('nonexistent.yaml')


def test_validate_config_valid(monkeypatch):
    """Test validation of valid config"""
    monkeypatch.setenv('TELEGRAM_API_ID', '12345678')
    monkeypatch.setenv('TELEGRAM_API_HASH', 'abcdef1234567890')
    monkeypatch.setenv('TELEGRAM_PHONE', '+886912345678')

    config = {
        'api_id': 12345678,
        'api_hash': 'abcdef1234567890',
        'phone': '+886912345678',
        'channels': [
            {'username': '@test', 'limit': 100}
        ],
        'settings': {'default_fetch_limit': 100}
    }

    assert validate_config(config) is True


def test_validate_config_invalid_api_id():
    """Test validation fails for non-integer API ID"""
    config = {
        'api_id': 'not_an_integer',
        'api_hash': 'abcdef',
        'phone': '+886912345678',
        'channels': [{'username': '@test', 'limit': 100}],
        'settings': {}
    }

    with pytest.raises(ValueError, match="api_id must be an integer"):
        validate_config(config)


def test_validate_config_invalid_phone():
    """Test validation fails for invalid phone format"""
    config = {
        'api_id': 12345678,
        'api_hash': 'abcdef',
        'phone': '0912345678',  # Missing +
        'channels': [{'username': '@test', 'limit': 100}],
        'settings': {}
    }

    with pytest.raises(ValueError, match="phone must start with"):
        validate_config(config)


def test_validate_config_empty_channels():
    """Test validation fails for empty channels list"""
    config = {
        'api_id': 12345678,
        'api_hash': 'abcdef',
        'phone': '+886912345678',
        'channels': [],
        'settings': {}
    }

    with pytest.raises(ValueError, match="At least one channel must be configured"):
        validate_config(config)


def test_validate_config_channel_missing_username():
    """Test validation fails for channel without username"""
    config = {
        'api_id': 12345678,
        'api_hash': 'abcdef',
        'phone': '+886912345678',
        'channels': [{'limit': 100}],  # Missing username
        'settings': {}
    }

    with pytest.raises(ValueError, match="missing 'username' field"):
        validate_config(config)


def test_validate_config_channel_invalid_limit():
    """Test validation fails for invalid limit"""
    config = {
        'api_id': 12345678,
        'api_hash': 'abcdef',
        'phone': '+886912345678',
        'channels': [{'username': '@test', 'limit': -10}],  # Negative limit
        'settings': {}
    }

    with pytest.raises(ValueError, match="limit must be positive integer"):
        validate_config(config)
