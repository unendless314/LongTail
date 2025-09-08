"""
Configuration management for Phase 9 URL Crawler.
Centralizes environment variable parsing and validation.
"""

import os
from datetime import datetime
from typing import List, Optional
from pathlib import Path


class Config:
    """Central configuration manager for all environment variables."""
    
    # Database and Input Configuration
    PHASE8_DB_PATH = os.getenv('PHASE8_DB_PATH', '../phase8-smart-screening/data/index.db')
    
    # Output Directories
    OUTPUT_RAW_DIR = os.getenv('OUTPUT_RAW_DIR', 'data/output/raw')
    OUTPUT_PROCESSED_DIR = os.getenv('OUTPUT_PROCESSED_DIR', 'data/output/processed')
    LOGS_DIR = os.getenv('LOGS_DIR', 'data/logs')
    ANALYTICS_DIR = os.getenv('ANALYTICS_DIR', 'data/analytics')
    
    # SQLite Reader Default Filters (至少一個條件避免無條件大查詢)
    DEFAULT_RESULT_FILTER = os.getenv('DEFAULT_RESULT_FILTER', 'relevant').split(',')
    DEFAULT_CONFIDENCE_FILTER = os.getenv('DEFAULT_CONFIDENCE_FILTER', 'high,medium').split(',')
    DEFAULT_PUBLISHED_FROM = os.getenv('DEFAULT_PUBLISHED_FROM')  # YYYY-MM-DD format
    DEFAULT_PUBLISHED_TO = os.getenv('DEFAULT_PUBLISHED_TO')     # YYYY-MM-DD format
    
    # Web Crawler Configuration
    CRAWL_TIMEOUT = int(os.getenv('CRAWL_TIMEOUT', '30'))
    CRAWL_USER_AGENT = os.getenv('CRAWL_USER_AGENT', 'Mozilla/5.0 (compatible; Phase9Crawler/1.0)')
    CRAWL_JAVASCRIPT = os.getenv('CRAWL_JAVASCRIPT', 'true').lower() == 'true'
    CRAWL_RETRIES = int(os.getenv('CRAWL_RETRIES', '3'))
    CRAWL_WAIT_TIME = int(os.getenv('CRAWL_WAIT_TIME', '2'))
    
    # LLM Configuration
    LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'openai')
    LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-4o-mini')
    LLM_TEMPERATURE = float(os.getenv('LLM_TEMPERATURE', '1.0'))
    LLM_MAX_TOKENS = int(os.getenv('LLM_MAX_TOKENS', '8000'))
    
    # API Keys
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
    
    # Prompt Configuration
    PROMPTS_DIR = os.getenv('PROMPTS_DIR', 'prompts')
    DEFAULT_PROMPT = os.getenv('DEFAULT_PROMPT', 'v1_basic')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
    
    # Performance Limits
    MAX_MEMORY_MB = int(os.getenv('MAX_MEMORY_MB', '2048'))
    MAX_FILE_SIZE_MB = int(os.getenv('MAX_FILE_SIZE_MB', '10'))
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', '1000000'))
    
    @classmethod
    def get_api_key(cls, provider: str) -> Optional[str]:
        """Get API key for specified LLM provider."""
        if provider == 'openai':
            return cls.OPENAI_API_KEY
        elif provider == 'anthropic':
            return cls.ANTHROPIC_API_KEY
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
    
    @classmethod
    def validate_required_config(cls) -> None:
        """Validate required configuration is present."""
        # At least one API key must be configured
        if not cls.OPENAI_API_KEY and not cls.ANTHROPIC_API_KEY:
            raise ValueError("At least one LLM API key must be configured (OPENAI_API_KEY or ANTHROPIC_API_KEY)")
        
        # Database path must exist
        if not Path(cls.PHASE8_DB_PATH).exists():
            raise ValueError(f"Phase 8 database not found at: {cls.PHASE8_DB_PATH}")
        
        # Validate default filters contain at least one condition
        if not cls.DEFAULT_RESULT_FILTER and not cls.DEFAULT_CONFIDENCE_FILTER and not cls.DEFAULT_PUBLISHED_FROM:
            raise ValueError("At least one default filter must be set to avoid unconditional large queries")
    
    @classmethod
    def parse_date_filter(cls, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string (YYYY-MM-DD) to datetime object."""
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            raise ValueError(f"Invalid date format: {date_str}. Expected YYYY-MM-DD")