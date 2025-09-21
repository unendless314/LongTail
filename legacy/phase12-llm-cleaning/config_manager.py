import yaml
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv


@dataclass
class LLMConfig:
    model: str
    temperature: float
    max_completion_tokens: int
    api_base_url: Optional[str] = None
    timeout: int = 120


@dataclass
class ProcessingConfig:
    batch_size: int
    retry_attempts: int
    prompt_template: str


@dataclass
class LoggingConfig:
    level: str
    enable_stats: bool


@dataclass
class PathsConfig:
    input_dir: str
    output_dir: str
    log_dir: str


@dataclass
class Config:
    llm: LLMConfig
    processing: ProcessingConfig
    logging: LoggingConfig
    paths: PathsConfig


class ConfigManager:
    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config_path = Path(config_path)
        self.project_root = Path(__file__).parent
        load_dotenv()
        self.config = self._load_config()
    
    def _load_config(self) -> Config:
        config_file = self.project_root / self.config_path
        
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_file}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        return Config(
            llm=LLMConfig(**data['llm']),
            processing=ProcessingConfig(**data['processing']),
            logging=LoggingConfig(**data['logging']),
            paths=PathsConfig(**data['paths'])
        )
    
    def get_prompt_template(self, template_name: str = None) -> str:
        template_name = template_name or self.config.processing.prompt_template
        template_path = self.project_root / "config" / "prompts" / template_name
        
        if not template_path.exists():
            raise FileNotFoundError(f"Prompt template not found: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    
    def get_llm_params(self) -> dict:
        return {
            "model": self.config.llm.model,
            "temperature": self.config.llm.temperature,
            "max_completion_tokens": self.config.llm.max_completion_tokens,
            "base_url": self.config.llm.api_base_url,
            "timeout": self.config.llm.timeout
        }
    
    def get_openai_api_key(self) -> str:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        return api_key
    
    def get_absolute_path(self, relative_path: str) -> Path:
        return self.project_root / relative_path