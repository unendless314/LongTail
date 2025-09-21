#!/usr/bin/env python3
"""
Core configuration primitives (no CLI):
- ConfigError
- Config class (env parsing, validation, grouped getters, reload)
- get_config helper
"""

import logging
import os
import shutil
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """配置錯誤異常"""
    pass


class Config:
    """配置管理類 - 基於 .env 配置"""

    # 環境變數鍵名映射
    ENV_KEYS = {
        # API Keys
        'openai_key': 'OPENAI_API_KEY',
        'claude_key': 'CLAUDE_API_KEY',
        'claude_key_alt': 'ANTHROPIC_API_KEY',

        # OpenAI LLM 配置
        'openai_model': 'OPENAI_MODEL',
        'openai_max_tokens': 'OPENAI_MAX_TOKENS',
        'openai_temperature': 'OPENAI_TEMPERATURE',
        'openai_rate_limit': 'OPENAI_RATE_LIMIT',

        # Claude LLM 配置
        'claude_model': 'CLAUDE_MODEL',
        'claude_max_tokens': 'CLAUDE_MAX_TOKENS',
        'claude_temperature': 'CLAUDE_TEMPERATURE',
        'claude_rate_limit': 'CLAUDE_RATE_LIMIT',

        # Stage 1 處理配置
        'stage1_batch_size': 'STAGE1_BATCH_SIZE',
        'stage1_max_retries': 'STAGE1_MAX_RETRIES',
        'stage1_timeout': 'STAGE1_TIMEOUT_SECONDS',
        'stage1_prompt_file': 'STAGE1_SYSTEM_PROMPT_FILE',

        # Stage 2 處理配置
        'stage2_batch_size': 'STAGE2_BATCH_SIZE',
        'stage2_max_retries': 'STAGE2_MAX_RETRIES',
        'stage2_timeout': 'STAGE2_TIMEOUT_SECONDS',
        'stage2_prompt_file': 'STAGE2_SYSTEM_PROMPT_FILE',

        # RSS 配置
        'rss_request_timeout': 'RSS_REQUEST_TIMEOUT',
        'rss_request_delay': 'RSS_REQUEST_DELAY',
        'rss_max_retries': 'RSS_MAX_RETRIES',
        'rss_backoff_base': 'RSS_BACKOFF_BASE',
        'rss_max_errors': 'RSS_MAX_ERRORS',
        'rss_user_agent': 'RSS_USER_AGENT',
        'rss_progress_interval': 'RSS_PROGRESS_INTERVAL',
        'rss_update_hours': 'RSS_UPDATE_HOURS',
        'rss_time_estimate_factor': 'RSS_TIME_ESTIMATE_FACTOR',
        'rss_title_max_length': 'RSS_TITLE_MAX_LENGTH',
        'rss_lead_max_length': 'RSS_LEAD_MAX_LENGTH',

        # 存儲配置
        'database_path': 'DATABASE_PATH',
        'content_base_path': 'CONTENT_BASE_PATH',
        'results_path': 'RESULTS_PATH',
        'backup_enabled': 'BACKUP_ENABLED',

        # 日誌配置
        'log_level': 'LOG_LEVEL',
        'log_file': 'LOG_FILE',
        'log_max_size_mb': 'LOG_MAX_SIZE_MB',
        'log_backup_count': 'LOG_BACKUP_COUNT',

        # 安全配置
        'hide_api_keys': 'HIDE_API_KEYS_IN_LOGS',
        'token_alerts_enabled': 'TOKEN_USAGE_ALERTS_ENABLED',
        'daily_token_limit': 'DAILY_TOKEN_LIMIT',
        'daily_cost_limit': 'DAILY_COST_LIMIT_USD',

        # 性能配置
        'max_concurrent_requests': 'MAX_CONCURRENT_REQUESTS',
        'request_delay_ms': 'REQUEST_DELAY_MS',
        'memory_limit_mb': 'MEMORY_LIMIT_MB'
    }

    # 預設值配置
    DEFAULTS = {
        # LLM 預設值
        'openai_model': 'gpt-4o-mini',
        'openai_max_tokens': 200,
        'openai_temperature': 1.0,
        'openai_rate_limit': 60,

        'claude_model': 'claude-3-haiku-20240307',
        'claude_max_tokens': 200,
        'claude_temperature': 0.1,
        'claude_rate_limit': 60,

        # 處理預設值
        'stage1_batch_size': 50,
        'stage1_max_retries': 1,
        'stage1_timeout': 120,
        'stage1_prompt_file': 'prompts/stage1_system.txt',

        'stage2_batch_size': 10,
        'stage2_max_retries': 2,
        'stage2_timeout': 300,
        'stage2_prompt_file': 'prompts/stage2_system.txt',

        # RSS 預設值
        'rss_request_timeout': 30,
        'rss_request_delay': 1,
        'rss_max_retries': 3,
        'rss_backoff_base': 2,
        'rss_max_errors': 10,
        'rss_user_agent': 'Phase8-RSS-Fetcher/1.0',
        'rss_progress_interval': 10,
        'rss_update_hours': 24,
        'rss_time_estimate_factor': 3,
        'rss_title_max_length': 500,
        'rss_lead_max_length': 1000,

        # 存儲預設值
        'database_path': 'data/index.db',
        'content_base_path': 'data/content',
        'results_path': 'data/results',
        'backup_enabled': True,

        # 日誌預設值
        'log_level': 'INFO',
        'log_file': 'logs/system.log',
        'log_max_size_mb': 10,
        'log_backup_count': 5,

        # 安全預設值
        'hide_api_keys': True,
        'token_alerts_enabled': True,
        'daily_token_limit': 100000,
        'daily_cost_limit': 10.0,

        # 性能預設值
        'max_concurrent_requests': 5,
        'request_delay_ms': 100,
        'memory_limit_mb': 1024
    }

    def __init__(self):
        self.env_file = Path(".env")
        self.sample_file = Path(".env.sample")
        self._load_config()

    def _load_config(self):
        """載入環境變數配置，必要時自動初始化"""
        if not self.env_file.exists():
            if self.sample_file.exists():
                print(f"📋 .env 不存在，從 {self.sample_file} 複製...")
                shutil.copy(self.sample_file, self.env_file)
                print("✅ 已創建 .env，請填入您的 API keys")
            else:
                raise ConfigError(
                    f"❌ 配置檔案不存在: {self.env_file} 和 {self.sample_file} 都找不到"
                )

        self._load_env_file()
        self._validate_config()

    def _parse_env_line(self, line: str) -> Optional[Tuple[str, str]]:
        line = line.strip()
        if not line or line.startswith('#'):
            return None
        if '=' not in line:
            return None
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if '#' in value:
            in_quotes = False
            quote_char = None
            for i, char in enumerate(value):
                if char in ['"', "'"] and (i == 0 or value[i-1] != '\\'):
                    if not in_quotes:
                        in_quotes = True
                        quote_char = char
                    elif char == quote_char:
                        in_quotes = False
                        quote_char = None
                elif char == '#' and not in_quotes:
                    value = value[:i].strip()
                    break
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1]
        return (key, value)

    def _load_env_file(self):
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    parsed = self._parse_env_line(line)
                    if parsed is None:
                        continue
                    key, value = parsed
                    os.environ[key] = value
        except Exception as e:
            raise ConfigError(f"❌ 讀取 .env 檔案失敗: {e}")

    def _load_env_map(self) -> Dict[str, str]:
        env_map: Dict[str, str] = {}
        try:
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    parsed = self._parse_env_line(line)
                    if parsed is None:
                        continue
                    key, value = parsed
                    env_map[key] = value
        except Exception as e:
            raise ConfigError(f"❌ 讀取 .env 檔案失敗: {e}")
        return env_map

    def _validate_config(self):
        errors = []
        openai_key = self.get_env('OPENAI_API_KEY')
        claude_key = self.get_env('CLAUDE_API_KEY') or self.get_env('ANTHROPIC_API_KEY')
        if not openai_key and not claude_key:
            errors.append("至少需要設定一個 API key (OPENAI_API_KEY 或 CLAUDE_API_KEY)")
        if openai_key and not openai_key.startswith('sk-'):
            errors.append("OPENAI_API_KEY 格式錯誤，應該以 'sk-' 開頭")
        if openai_key == 'sk-your-openai-api-key-here':
            errors.append("OPENAI_API_KEY 尚未設定，請替換為真實的 API key")
        if claude_key == 'your-claude-api-key-here':
            errors.append("CLAUDE_API_KEY 尚未設定，請替換為真實的 API key")
        numeric_params = [
            ('OPENAI_MAX_TOKENS', 1, 100000),
            ('CLAUDE_MAX_TOKENS', 1, 100000),
            ('OPENAI_TEMPERATURE', 0.0, 1.0),
            ('CLAUDE_TEMPERATURE', 0.0, 1.0),
            ('STAGE1_BATCH_SIZE', 1, 1000),
            ('STAGE2_BATCH_SIZE', 1, 100),
            ('RSS_REQUEST_TIMEOUT', 1, 300),
            ('RSS_MAX_RETRIES', 0, 10),
            ('DAILY_TOKEN_LIMIT', 1000, 10000000),
            ('DAILY_COST_LIMIT_USD', 0.1, 1000.0)
        ]
        for param, min_val, max_val in numeric_params:
            value = self.get_env(param)
            if value:
                try:
                    num_val = float(value) if '.' in str(min_val) or '.' in str(max_val) else int(value)
                    if not (min_val <= num_val <= max_val):
                        errors.append(f"{param}={value} 超出範圍 [{min_val}, {max_val}]")
                except ValueError:
                    errors.append(f"{param}={value} 不是有效的數值")
        if errors:
            raise ConfigError(
                f"❌ 配置驗證失敗:\n" +
                "\n".join(f"  • {error}" for error in errors) +
                f"\n💡 請修改 {self.env_file} 後重試"
            )

    def _validate_config_map(self, env_map: Dict[str, str]):
        errors = []

        def mget(key: str, default: Optional[str] = None) -> Optional[str]:
            return env_map.get(key, default)

        openai_key = mget('OPENAI_API_KEY')
        claude_key = mget('CLAUDE_API_KEY') or mget('ANTHROPIC_API_KEY')
        if not openai_key and not claude_key:
            errors.append("至少需要設定一個 API key (OPENAI_API_KEY 或 CLAUDE_API_KEY)")
        if openai_key and not openai_key.startswith('sk-'):
            errors.append("OPENAI_API_KEY 格式錯誤，應該以 'sk-' 開頭")
        if openai_key == 'sk-your-openai-api-key-here':
            errors.append("OPENAI_API_KEY 尚未設定，請替換為真實的 API key")
        if claude_key == 'your-claude-api-key-here':
            errors.append("CLAUDE_API_KEY 尚未設定，請替換為真實的 API key")
        numeric_params = [
            ('OPENAI_MAX_TOKENS', 1, 100000),
            ('CLAUDE_MAX_TOKENS', 1, 100000),
            ('OPENAI_TEMPERATURE', 0.0, 1.0),
            ('CLAUDE_TEMPERATURE', 0.0, 1.0),
            ('STAGE1_BATCH_SIZE', 1, 1000),
            ('STAGE2_BATCH_SIZE', 1, 100),
            ('RSS_REQUEST_TIMEOUT', 1, 300),
            ('RSS_MAX_RETRIES', 0, 10),
            ('DAILY_TOKEN_LIMIT', 1000, 10000000),
            ('DAILY_COST_LIMIT_USD', 0.1, 1000.0)
        ]
        for param, min_val, max_val in numeric_params:
            value = mget(param)
            if value is not None and value != "":
                try:
                    num_val = float(value) if '.' in str(min_val) or '.' in str(max_val) else int(value)
                    if not (min_val <= num_val <= max_val):
                        errors.append(f"{param}={value} 超出範圍 [{min_val}, {max_val}]")
                except ValueError:
                    errors.append(f"{param}={value} 不是有效的數值")
        if errors:
            raise ConfigError(
                f"❌ 配置驗證失敗:\n" +
                "\n".join(f"  • {error}" for error in errors) +
                f"\n💡 請修改 {self.env_file} 後重試"
            )

    def get_env(self, key: str, default: Any = None) -> Optional[str]:
        return os.environ.get(key, default)

    def get_env_bool(self, key: str, default: bool = False) -> bool:
        value = str(self.get_env(key, str(default))).lower()
        return value in ('true', '1', 'yes', 'on')

    def get_env_int(self, key: str, default: int = 0) -> int:
        value = self.get_env(key, str(default))
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def get_env_float(self, key: str, default: float = 0.0) -> float:
        value = self.get_env(key, str(default))
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def get_config_value(self, config_key: str, value_type: type = str):
        env_key = self.ENV_KEYS.get(config_key)
        if not env_key:
            raise ConfigError(f"未知的配置鍵: {config_key}")
        default_value = self.DEFAULTS.get(config_key)
        if default_value is None:
            raise ConfigError(f"配置鍵 {config_key} 沒有預設值")
        if value_type == int:
            return self.get_env_int(env_key, default_value)
        elif value_type == float:
            return self.get_env_float(env_key, default_value)
        elif value_type == bool:
            return self.get_env_bool(env_key, default_value)
        else:
            return self.get_env(env_key, default_value)

    def get_api_key(self, provider: str) -> str:
        if provider.lower() == 'openai':
            key = self.get_env('OPENAI_API_KEY')
            if not key:
                raise ConfigError(
                    f"❌ 未設定 OPENAI_API_KEY\n"
                    f"💡 請在 {self.env_file} 中設定您的 OpenAI API key"
                )
            if key == 'sk-your-openai-api-key-here':
                raise ConfigError(
                    f"❌ OPENAI_API_KEY 尚未設定\n"
                    f"💡 請將 .env 中的預設值替換為您的真實 API key"
                )
            return key
        elif provider.lower() == 'claude':
            key = self.get_env('CLAUDE_API_KEY') or self.get_env('ANTHROPIC_API_KEY')
            if not key:
                raise ConfigError(
                    f"❌ 未設定 CLAUDE_API_KEY/ANTHROPIC_API_KEY\n"
                    f"💡 請在 {self.env_file} 中設定您的 Claude/Anthropic API key"
                )
            if key in ('your-claude-api-key-here', 'your-api-key-here'):
                raise ConfigError(
                    f"❌ CLAUDE/ANTHROPIC API KEY 尚未設定\n"
                    f"💡 請將 .env 中的預設值替換為您的真實 API key"
                )
            return key
        else:
            raise ConfigError(f"❌ 未知的提供商: {provider}")

    def get_llm_config(self, provider: str) -> Dict[str, Any]:
        if provider.lower() == 'openai':
            return {
                'model': self.get_config_value('openai_model', str),
                'max_tokens': self.get_config_value('openai_max_tokens', int),
                'temperature': self.get_config_value('openai_temperature', float),
                'rate_limit': self.get_config_value('openai_rate_limit', int)
            }
        elif provider.lower() == 'claude':
            return {
                'model': self.get_config_value('claude_model', str),
                'max_tokens': self.get_config_value('claude_max_tokens', int),
                'temperature': self.get_config_value('claude_temperature', float),
                'rate_limit': self.get_config_value('claude_rate_limit', int)
            }
        elif provider.lower() == 'mock':
            return {
                'model': 'mock-llm-v1',
                'max_tokens': 200,
                'temperature': 0.1,
                'rate_limit': 0
            }
        else:
            raise ConfigError(f"❌ 未知的 LLM 提供商: {provider}")

    def get_processing_config(self, stage: str = "stage1") -> Dict[str, Any]:
        if stage.lower() == 'stage1':
            return {
                'batch_size': self.get_config_value('stage1_batch_size', int),
                'max_retries': self.get_config_value('stage1_max_retries', int),
                'timeout_seconds': self.get_config_value('stage1_timeout', int)
            }
        elif stage.lower() == 'stage2':
            return {
                'batch_size': self.get_config_value('stage2_batch_size', int),
                'max_retries': self.get_config_value('stage2_max_retries', int),
                'timeout_seconds': self.get_config_value('stage2_timeout', int)
            }
        else:
            raise ConfigError(f"❌ 未知的處理階段: {stage}")

    def get_rss_config(self) -> Dict[str, Any]:
        return {
            'request_timeout': self.get_config_value('rss_request_timeout', int),
            'request_delay': self.get_config_value('rss_request_delay', int),
            'max_retries': self.get_config_value('rss_max_retries', int),
            'backoff_base': self.get_config_value('rss_backoff_base', int),
            'max_errors': self.get_config_value('rss_max_errors', int),
            'user_agent': self.get_config_value('rss_user_agent', str),
            'progress_interval': self.get_config_value('rss_progress_interval', int),
            'update_hours': self.get_config_value('rss_update_hours', int),
            'time_estimate_factor': self.get_config_value('rss_time_estimate_factor', int),
            'title_max_length': self.get_config_value('rss_title_max_length', int),
            'lead_max_length': self.get_config_value('rss_lead_max_length', int)
        }

    def get_storage_config(self) -> Dict[str, Any]:
        return {
            'database_path': self.get_config_value('database_path', str),
            'content_base_path': self.get_config_value('content_base_path', str),
            'results_path': self.get_config_value('results_path', str),
            'backup_enabled': self.get_config_value('backup_enabled', bool)
        }

    def get_logging_config(self) -> Dict[str, Any]:
        return {
            'level': self.get_config_value('log_level', str),
            'file': self.get_config_value('log_file', str),
            'max_size_mb': self.get_config_value('log_max_size_mb', int),
            'backup_count': self.get_config_value('log_backup_count', int)
        }

    def get_security_config(self) -> Dict[str, Any]:
        return {
            'hide_api_keys_in_logs': self.get_config_value('hide_api_keys', bool),
            'token_usage_alerts': {
                'enabled': self.get_config_value('token_alerts_enabled', bool),
                'daily_limit': self.get_config_value('daily_token_limit', int),
                'cost_limit_usd': self.get_config_value('daily_cost_limit', float)
            }
        }

    def get_performance_config(self) -> Dict[str, Any]:
        return {
            'max_concurrent_requests': self.get_config_value('max_concurrent_requests', int),
            'request_delay_ms': self.get_config_value('request_delay_ms', int),
            'memory_limit_mb': self.get_config_value('memory_limit_mb', int)
        }

    def get_prompt_config(self) -> Dict[str, str]:
        return {
            'stage1_prompt_file': self.get_config_value('stage1_prompt_file', str),
            'stage2_prompt_file': self.get_config_value('stage2_prompt_file', str)
        }

    def reload(self) -> bool:
        try:
            logger.info("🔄 開始重載配置...")
            if not self.env_file.exists() and self.sample_file.exists():
                shutil.copy(self.sample_file, self.env_file)
            env_map = self._load_env_map()
            self._validate_config_map(env_map)
            managed_keys = set(self.ENV_KEYS.values())
            for key in list(os.environ.keys()):
                if key in managed_keys:
                    del os.environ[key]
            for key, value in env_map.items():
                os.environ[key] = value
            logger.info("✅ 配置重載成功")
            return True
        except Exception as e:
            logger.error(f"❌ 配置重載失敗: {e}")
            return False

    def load_system_prompt(self, prompt_file_path: str, default_prompt: str = "") -> str:
        try:
            if prompt_file_path and Path(prompt_file_path).exists():
                with open(prompt_file_path, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:
                        return content
                    else:
                        logger.warning(f"提示詞檔案為空: {prompt_file_path}")
            else:
                logger.info(f"提示詞檔案不存在: {prompt_file_path}，使用預設提示詞")
            if default_prompt:
                return default_prompt
            else:
                raise ConfigError(f"提示詞檔案不存在且沒有提供預設值: {prompt_file_path}")
        except Exception as e:
            logger.error(f"載入提示詞檔案失敗 {prompt_file_path}: {e}")
            if default_prompt:
                return default_prompt
            else:
                raise ConfigError(f"載入提示詞失敗: {e}")


def get_config() -> Config:
    try:
        return Config()
    except ConfigError as e:
        print(f"\n{e}\n")
        raise

