"""Configuration management using Pydantic settings."""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # OpenAI Configuration
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    
    # Budget Control
    max_budget_usd: float = Field(default=50.0, alias="MAX_BUDGET_USD")
    budget_soft_cap_pct: float = Field(default=0.90, alias="BUDGET_SOFT_CAP_PCT")
    budget_throttle_pct: float = Field(default=0.85, alias="BUDGET_THROTTLE_PCT")
    
    # Crawler Settings
    enable_crawl4ai: bool = Field(default=True, alias="ENABLE_CRAWL4AI")
    crawl4ai_use_llm: bool = Field(default=False, alias="CRAWL4AI_USE_LLM")
    crawler_rate_limit_per_minute: int = Field(default=30, alias="CRAWLER_RATE_LIMIT_PER_MINUTE")
    crawler_timeout_seconds: int = Field(default=30, alias="CRAWLER_TIMEOUT_SECONDS")
    
    # File Paths
    phase1_input_path: str = Field(default="data/input/phase1_articles.csv", alias="PHASE1_INPUT_PATH")
    output_dir: str = Field(default="data/output", alias="OUTPUT_DIR")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="allow"
    )
    
    @property
    def output_path(self) -> Path:
        """Get output directory as Path object."""
        return Path(self.output_dir)
    
    @property
    def input_path(self) -> Path:
        """Get input file as Path object."""
        return Path(self.phase1_input_path)


# Global settings instance
settings = Settings()