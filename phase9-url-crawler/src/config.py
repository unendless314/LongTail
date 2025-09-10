"""
Configuration management for Phase 9 URL Crawler.
Centralizes environment variable parsing and validation.
"""

import os
import logging
import re
from datetime import datetime
from typing import List, Optional
from pathlib import Path

# Load .env file
try:
    from dotenv import load_dotenv
    # Try to load .env from current working directory and parent directories
    load_dotenv(override=True)
    load_dotenv('.env', override=True)  # Explicit path
except ImportError:
    pass  # dotenv not installed, will use system environment only


class Config:
    """Central configuration manager for all environment variables."""
    
    def __init__(self, env_dict=None):
        """
        Initialize configuration from environment variables or provided dict.
        
        Args:
            env_dict: Optional dictionary to override environment variables (for testing)
        """
        self._env = env_dict or os.environ
        self._load_config()
    
    def _load_config(self):
        """Load all configuration from environment."""
        # Database and Input Configuration
        # New repository: use DB_PATH only (no legacy PHASE8 names)
        self.DB_PATH = self._env.get('DB_PATH', 'data/index.db')
    
        # Output Directories
        self.OUTPUT_RAW_DIR = self._env.get('OUTPUT_RAW_DIR', 'data/output/raw')
        self.OUTPUT_PROCESSED_DIR = self._env.get('OUTPUT_PROCESSED_DIR', 'data/output/processed')
        self.LOGS_DIR = self._env.get('LOGS_DIR', 'data/logs')
        self.ANALYTICS_DIR = self._env.get('ANALYTICS_DIR', 'data/analytics')
        
        # SQLite Reader Default Filters (至少一個條件避免無條件大查詢)
        self.DEFAULT_RESULT_FILTER = self._parse_comma_list(
            self._env.get('DEFAULT_RESULT_FILTER', 'relevant'))
        self.DEFAULT_CONFIDENCE_FILTER = self._parse_comma_list(
            self._env.get('DEFAULT_CONFIDENCE_FILTER', 'high,medium'))
        self.DEFAULT_PUBLISHED_FROM = self._env.get('DEFAULT_PUBLISHED_FROM')  # YYYY-MM-DD format
        self.DEFAULT_PUBLISHED_TO = self._env.get('DEFAULT_PUBLISHED_TO')     # YYYY-MM-DD format
    
        # Web Crawler Configuration
        self.CRAWL_TIMEOUT = int(self._env.get('CRAWL_TIMEOUT', '30'))
        self.CRAWL_USER_AGENT = self._env.get('CRAWL_USER_AGENT', 'Mozilla/5.0 (compatible; Phase9Crawler/1.0)')
        self.CRAWL_JAVASCRIPT = self._parse_boolean(self._env.get('CRAWL_JAVASCRIPT', 'true'))
        self.CRAWL_RETRIES = int(self._env.get('CRAWL_RETRIES', '3'))
        self.RETRY_INTERVAL = int(self._env.get('RETRY_INTERVAL', '2'))
    
        # LLM Configuration
        self.LLM_PROVIDER = self._env.get('LLM_PROVIDER', 'openai')
        # Use gpt-5-mini as the default model per docs
        self.LLM_MODEL = self._env.get('LLM_MODEL', 'gpt-5-mini')
        self.LLM_TEMPERATURE = float(self._env.get('LLM_TEMPERATURE', '1.0'))
        self.LLM_MAX_TOKENS = int(self._env.get('LLM_MAX_TOKENS', '8000'))
    
        # API Keys
        self.OPENAI_API_KEY = self._env.get('OPENAI_API_KEY')
        self.ANTHROPIC_API_KEY = self._env.get('ANTHROPIC_API_KEY')
    
        # Prompt Configuration
        self.PROMPTS_DIR = self._env.get('PROMPTS_DIR', 'prompts')
        self.DEFAULT_PROMPT = self._env.get('DEFAULT_PROMPT', 'v1_basic')
    
        # Storage Configuration
        self.DEFAULT_PROJECT = self._env.get('DEFAULT_PROJECT', 'general')
    
        # Logging Configuration
        self.LOG_LEVEL = self._env.get('LOG_LEVEL', 'INFO').upper()
        
        # Observability Configuration (Epic 7)
        self.PROGRESS_DB_PATH = self._env.get('PROGRESS_DB_PATH', 'data/progress.db')
        self.ENABLE_EVENT_LOGGING = self._parse_boolean(self._env.get('ENABLE_EVENT_LOGGING', 'true'))
        self.REPORT_GENERATION = self._env.get('REPORT_GENERATION', 'manual').lower()  # manual|auto|off
    
        # Performance Limits
        self.MAX_MEMORY_USAGE = int(self._env.get('MAX_MEMORY_USAGE', '2048'))  # Aligned with env key name
        # File size limits use bytes consistently
        self.MAX_FILE_SIZE = int(self._env.get('MAX_FILE_SIZE', '10485760'))  # 10MB in bytes
        self.MAX_CONTENT_LENGTH = int(self._env.get('MAX_CONTENT_LENGTH', '1000000'))
    
    def _parse_comma_list(self, value: str) -> List[str]:
        """Parse comma-separated list, stripping whitespace and filtering empty values."""
        if not value:
            return []
        return [item.strip() for item in value.split(',') if item.strip()]
    
    def _parse_boolean(self, value: str) -> bool:
        """Parse boolean value from string, supporting various formats."""
        if not value:
            return False
        return value.lower() in ('true', '1', 'yes', 'on')
    
    @classmethod
    def load(cls, env_dict=None) -> 'Config':
        """Factory method to create new Config instance."""
        return cls(env_dict=env_dict)
    
    def reload_from_env(self):
        """Reload configuration from current environment."""
        self._env = os.environ
        self._load_config()
    
    def get_api_key(self, provider: str) -> Optional[str]:
        """Get API key for specified LLM provider."""
        if provider == 'openai':
            return self.OPENAI_API_KEY
        elif provider == 'anthropic':
            return self.ANTHROPIC_API_KEY
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
    
    def validate_required_config(self, dry_run: bool = False) -> None:
        """
        Validate required configuration is present.
        
        Args:
            dry_run: If True, skip checks that require actual I/O (e.g., DB existence)
        """
        # At least one API key must be configured
        if not self.OPENAI_API_KEY and not self.ANTHROPIC_API_KEY:
            raise ValueError("At least one LLM API key must be configured (OPENAI_API_KEY or ANTHROPIC_API_KEY)")
        
        # Database path must exist (skip in dry-run mode)
        if not dry_run and not Path(self.DB_PATH).exists():
            raise ValueError(f"Database not found at: {self.DB_PATH}")
        
        # Validate default filters contain at least one condition
        if (
            not self.DEFAULT_RESULT_FILTER
            and not self.DEFAULT_CONFIDENCE_FILTER
            and not self.DEFAULT_PUBLISHED_FROM
            and not self.DEFAULT_PUBLISHED_TO
        ):
            raise ValueError("At least one default filter must be set to avoid unconditional large queries")
        
        # Validate observability configuration (Epic 7)
        valid_report_modes = ['manual', 'auto', 'off']
        if self.REPORT_GENERATION not in valid_report_modes:
            raise ValueError(f"Invalid REPORT_GENERATION value: {self.REPORT_GENERATION}. Valid values: {valid_report_modes}")
    
    def parse_date_filter(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string (YYYY-MM-DD) to datetime object, handling empty strings."""
        if not date_str or date_str.strip() == '':
            return None
        try:
            return datetime.strptime(date_str.strip(), '%Y-%m-%d')
        except ValueError:
            raise ValueError(f"Invalid date format: {date_str}. Expected YYYY-MM-DD")
    
    def setup_logging(self):
        """Initialize logging with proper configuration and mask sensitive information."""
        logging.basicConfig(
            level=getattr(logging, self.LOG_LEVEL, logging.INFO),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        logger = logging.getLogger('phase9')
        logger.info("Phase 9 URL Crawler initialized")
        
        # Log configuration snapshot (with masked secrets)
        config_snapshot = self._get_masked_config_snapshot()
        logger.info(f"Configuration snapshot: {config_snapshot}")
        
        return logger
    
    def _get_masked_config_snapshot(self) -> dict:
        """Get configuration snapshot with API keys masked."""
        snapshot = {}
        for attr_name in dir(self):
            if (not attr_name.startswith('_') and 
                not callable(getattr(self, attr_name)) and
                attr_name.isupper()):
                
                value = getattr(self, attr_name)
                
                # Mask API keys
                if 'API_KEY' in attr_name:
                    snapshot[attr_name] = '*****' if value else None
                else:
                    snapshot[attr_name] = value
        
        return snapshot


# Create default global instance for backward compatibility
_default_config = None

def get_config() -> Config:
    """Get the default global configuration instance."""
    global _default_config
    if _default_config is None:
        _default_config = Config()
    return _default_config
