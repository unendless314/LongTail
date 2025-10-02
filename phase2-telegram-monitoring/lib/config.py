"""
Configuration management module
Loads and validates configuration from .env and config.yaml
"""

import yaml
from os import getenv
from dotenv import load_dotenv
from pathlib import Path
from typing import Optional, Dict, List, Any


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Load configuration from .env and config.yaml

    Args:
        config_path: Path to config YAML file (default: 'config.yaml')

    Returns:
        Configuration dict with API credentials, channels, and settings

    Raises:
        FileNotFoundError: If config.yaml not found
        ValueError: If required environment variables missing
    """
    # Load environment variables from .env
    load_dotenv()

    if config_path is None:
        config_path = 'config.yaml'

    # Load API credentials from environment
    api_id = getenv('TELEGRAM_API_ID')
    api_hash = getenv('TELEGRAM_API_HASH')
    phone = getenv('TELEGRAM_PHONE')

    # Validate required fields
    missing = []
    if not api_id:
        missing.append('TELEGRAM_API_ID')
    if not api_hash:
        missing.append('TELEGRAM_API_HASH')
    if not phone:
        missing.append('TELEGRAM_PHONE')

    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

    # Initialize config dict
    config = {
        'api_id': int(api_id),
        'api_hash': api_hash,
        'phone': phone
    }

    # Load YAML config
    yaml_path = Path(config_path)
    if not yaml_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(yaml_path, 'r', encoding='utf-8') as f:
        yaml_config = yaml.safe_load(f)

    # Parse channels with per-channel limits
    channels = []
    default_limit = yaml_config.get('settings', {}).get('default_fetch_limit', 100)

    for ch in yaml_config.get('channels', []):
        if isinstance(ch, dict):
            # Format: {username: "@...", limit: 50}
            channels.append({
                'username': ch['username'],
                'limit': ch.get('limit', default_limit)
            })
        else:
            # Format: plain string "@..." (convert to dict)
            channels.append({
                'username': ch,
                'limit': default_limit
            })

    config['channels'] = channels
    config['settings'] = yaml_config.get('settings', {})

    # Ensure default_fetch_limit exists in settings
    if 'default_fetch_limit' not in config['settings']:
        config['settings']['default_fetch_limit'] = 100

    return config


def validate_config(config: Dict[str, Any]) -> bool:
    """Validate configuration structure and values

    Args:
        config: Configuration dict from load_config()

    Returns:
        True if valid

    Raises:
        ValueError: If configuration is invalid
    """
    # Check required keys
    required_keys = ['api_id', 'api_hash', 'phone', 'channels', 'settings']
    missing = [k for k in required_keys if k not in config]
    if missing:
        raise ValueError(f"Missing required config keys: {', '.join(missing)}")

    # Validate api_id is integer
    if not isinstance(config['api_id'], int):
        raise ValueError("api_id must be an integer")

    # Validate phone format (basic check)
    if not config['phone'].startswith('+'):
        raise ValueError("phone must start with + (international format)")

    # Validate channels list
    if not isinstance(config['channels'], list):
        raise ValueError("channels must be a list")

    if len(config['channels']) == 0:
        raise ValueError("At least one channel must be configured")

    # Validate channel format
    for i, ch in enumerate(config['channels']):
        if not isinstance(ch, dict):
            raise ValueError(f"Channel {i} must be a dict")
        if 'username' not in ch:
            raise ValueError(f"Channel {i} missing 'username' field")
        if not ch['username'].startswith('@'):
            raise ValueError(f"Channel {i} username must start with @")
        if 'limit' not in ch:
            raise ValueError(f"Channel {i} missing 'limit' field")
        if not isinstance(ch['limit'], int) or ch['limit'] <= 0:
            raise ValueError(f"Channel {i} limit must be positive integer")

    return True


if __name__ == '__main__':
    # Test configuration loading
    try:
        config = load_config()
        validate_config(config)
        print("✅ Configuration loaded successfully")
        print(f"\n📋 API ID: {config['api_id']}")
        print(f"📱 Phone: {config['phone']}")
        print(f"\n📡 Channels ({len(config['channels'])}):")
        for ch in config['channels']:
            print(f"   - {ch['username']} (limit: {ch['limit']})")
        print(f"\n⚙️  Settings:")
        print(f"   - default_fetch_limit: {config['settings']['default_fetch_limit']}")
        print(f"   - log_level: {config['settings'].get('log_level', 'INFO')}")
        print(f"   - db_path: {config['settings'].get('db_path', 'data/telegram.db')}")
    except Exception as e:
        print(f"❌ Configuration error: {e}")
