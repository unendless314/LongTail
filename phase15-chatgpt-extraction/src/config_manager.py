"""
Phase 14 Configuration Manager
分层配置管理：.env 环境变量 + YAML 配置文件 + 默认值
优先级：environment variables > YAML config > defaults
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv


class ConfigManager:
    """配置管理器 - 支持分层配置和验证"""

    def __init__(self, config_path: str = "config/settings.yaml"):
        """
        初始化配置管理器

        Args:
            config_path: YAML 配置文件路径
        """
        self.config_path = config_path
        # 注意：日志器应该在主程序中统一初始化后再使用
        self.logger = logging.getLogger(__name__)

        # 加载配置
        self._load_dotenv()
        self.yaml_config = self._load_yaml_config()
        self.config = self._merge_config()

        # 验证配置
        self._validate_config()

        self.logger.info(f"Configuration loaded from: {config_path}")

    def _load_dotenv(self) -> None:
        """加载 .env 环境变量"""
        dotenv_path = Path(".env")
        if dotenv_path.exists():
            load_dotenv(dotenv_path)
            self.logger.debug("Loaded .env file")
        else:
            self.logger.debug("No .env file found, using system environment variables only")

    def _load_yaml_config(self) -> Dict[str, Any]:
        """
        加载 YAML 配置文件

        Returns:
            解析后的配置字典

        Raises:
            FileNotFoundError: 配置文件不存在
            yaml.YAMLError: YAML 格式错误
        """
        config_file = Path(self.config_path)

        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            if config is None:
                config = {}

            self.logger.debug(f"Loaded YAML config: {len(config)} sections")
            return config

        except yaml.YAMLError as e:
            raise yaml.YAMLError(f"Invalid YAML format in {self.config_path}: {e}")

    def _get_default_config(self) -> Dict[str, Any]:
        """
        获取默认配置

        Returns:
            默认配置字典
        """
        return {
            'database': {
                'path': '../phase8-smart-screening/data/index.db'
            },
            'chatgpt': {
                'model': 'gpt-5-mini',
                'timeout': 120,
                'max_retries': 3,
                'prompt_file': 'config/prompts/default.txt'
            },
            'query': {
                'result': ['relevant'],
                'confidence': ['high'],
                'limit': 10,
                'published_after': None,
                'order_by': 'published',
                'order_direction': 'DESC'
            },
            'output': {
                'markdown_dir': 'data/output/markdown',
                'logs_dir': 'data/output/logs',
                'filename_template': '{url_id}_{title}'
            },
            'processing': {
                'min_content_length': 100,
                'batch_size': 10
            },
            'logging': {
                'level': 'INFO'
            }
        }

    def _merge_config(self) -> Dict[str, Any]:
        """
        合并配置：environment variables > YAML > defaults

        Returns:
            合并后的最终配置
        """
        # 从默认配置开始
        config = self._get_default_config()

        # 合并 YAML 配置（覆盖默认值）
        self._deep_merge(config, self.yaml_config)

        # 合并环境变量（最高优先级）
        env_overrides = self._extract_env_overrides()
        self._deep_merge(config, env_overrides)

        return config

    def _extract_env_overrides(self) -> Dict[str, Any]:
        """
        从环境变量提取配置覆盖

        Returns:
            环境变量配置字典
        """
        env_config = {}

        # 数据库配置
        if db_path := os.getenv('PHASE8_DB_PATH'):
            env_config.setdefault('database', {})['path'] = db_path
        elif db_path := os.getenv('DB_PATH'):  # 兼容旧版本
            env_config.setdefault('database', {})['path'] = db_path

        # Gemini API 配置
        if api_key := os.getenv('OPENAI_API_KEY'):
            env_config.setdefault('chatgpt', {})['api_key'] = api_key

        if model := os.getenv('OPENAI_MODEL'):
            env_config.setdefault('chatgpt', {})['model'] = model

        if timeout := os.getenv('TIMEOUT_SECONDS'):
            try:
                env_config.setdefault('chatgpt', {})['timeout'] = int(timeout)
            except ValueError:
                self.logger.warning(f"Invalid TIMEOUT_SECONDS value: {timeout}")

        if max_retries := os.getenv('MAX_RETRIES'):
            try:
                env_config.setdefault('chatgpt', {})['max_retries'] = int(max_retries)
            except ValueError:
                self.logger.warning(f"Invalid MAX_RETRIES value: {max_retries}")

        # 输出配置
        if output_dir := os.getenv('OUTPUT_DIR'):
            env_config.setdefault('output', {})['markdown_dir'] = f"{output_dir}/markdown"
            env_config.setdefault('output', {})['logs_dir'] = f"{output_dir}/logs"

        # 处理配置
        if batch_size := os.getenv('BATCH_SIZE'):
            try:
                env_config.setdefault('processing', {})['batch_size'] = int(batch_size)
            except ValueError:
                self.logger.warning(f"Invalid BATCH_SIZE value: {batch_size}")

        # 日志配置
        if log_level := os.getenv('LOG_LEVEL'):
            env_config.setdefault('logging', {})['level'] = log_level.upper()

        # ChatGPT 配置（备用）
        if openai_key := os.getenv('OPENAI_API_KEY'):
            env_config.setdefault('chatgpt', {})['api_key'] = openai_key

        if openai_model := os.getenv('OPENAI_MODEL'):
            env_config.setdefault('chatgpt', {})['model'] = openai_model

        return env_config

    def _deep_merge(self, target: Dict[str, Any], source: Dict[str, Any]) -> None:
        """
        深度合并字典

        Args:
            target: 目标字典（会被修改）
            source: 源字典
        """
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._deep_merge(target[key], value)
            else:
                target[key] = value

    def _validate_config(self) -> None:
        """
        验证配置的有效性

        Raises:
            ValueError: 配置验证失败
        """
        errors = []

        # 检查必需的配置项
        if not self.config.get('chatgpt', {}).get('api_key'):
            errors.append("OPENAI_API_KEY is required but not provided")

        if not self.config.get('database', {}).get('path'):
            errors.append("Database path is required but not provided")

        # 检查文件路径
        prompt_file = self.config.get('chatgpt', {}).get('prompt_file')
        if prompt_file and not Path(prompt_file).exists():
            errors.append(f"Prompt file not found: {prompt_file}")

        # 检查数值配置
        timeout = self.config.get('chatgpt', {}).get('timeout', 0)
        if not isinstance(timeout, int) or timeout <= 0:
            errors.append(f"Invalid timeout value: {timeout}")

        max_retries = self.config.get('chatgpt', {}).get('max_retries', 0)
        if not isinstance(max_retries, int) or max_retries < 0:
            errors.append(f"Invalid max_retries value: {max_retries}")

        if errors:
            raise ValueError("Configuration validation failed:\n" + "\n".join(f"- {error}" for error in errors))

        self.logger.debug("Configuration validation passed")

    def get_chatgpt_config(self) -> Dict[str, Any]:
        """
        获取 Gemini API 配置

        Returns:
            Gemini 配置字典
        """
        return self.config.get('chatgpt', {})

    def get_query_config(self) -> Dict[str, Any]:
        """
        获取查询配置

        Returns:
            查询配置字典
        """
        return self.config.get('query', {})

    def get_output_config(self) -> Dict[str, Any]:
        """
        获取输出配置

        Returns:
            输出配置字典
        """
        return self.config.get('output', {})

    def get_database_config(self) -> Dict[str, Any]:
        """
        获取数据库配置

        Returns:
            数据库配置字典
        """
        return self.config.get('database', {})

    def get_processing_config(self) -> Dict[str, Any]:
        """
        获取处理配置

        Returns:
            处理配置字典
        """
        return self.config.get('processing', {})

    def get_logging_config(self) -> Dict[str, Any]:
        """
        获取日志配置

        Returns:
            日志配置字典
        """
        return self.config.get('logging', {})

    def get_all_config(self) -> Dict[str, Any]:
        """
        获取完整配置

        Returns:
            完整配置字典的副本
        """
        return self.config.copy()

    def override_config(self, overrides: Dict[str, Any]) -> None:
        """
        运行时覆盖配置（用于 CLI 参数）

        Args:
            overrides: 要覆盖的配置字典
        """
        self._deep_merge(self.config, overrides)
        self.logger.debug(f"Applied config overrides: {overrides}")