"""
Phase 17 LLM篩選模塊 - 配置管理系統
分層配置載入：.env + YAML + 預設值
復用 Phase15 配置模式，輕量調整
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

from .models import ConfigData


class ConfigManager:
    def __init__(self, config_dir: str = "config"):
        """初始化配置管理器，載入分層配置"""
        self.config_dir = Path(config_dir)
        self.project_root = Path(__file__).parent.parent

        # 載入環境變數
        load_dotenv(self.project_root / ".env")

        # 載入 YAML 配置
        self.yaml_config = self._load_yaml_config()

        # 載入提示詞模板
        self.system_prompt = self._load_system_prompt()
        self.user_template = self._load_user_template()

    def _load_yaml_config(self) -> Dict[str, Any]:
        """載入 YAML 配置文件"""
        yaml_path = self.project_root / self.config_dir / "settings.yaml"
        if not yaml_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {yaml_path}")

        with open(yaml_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _load_system_prompt(self) -> str:
        """載入 system prompt"""
        prompt_path = self.project_root / self.config_dir / "prompts" / "system.txt"
        if not prompt_path.exists():
            raise FileNotFoundError(f"System prompt 不存在: {prompt_path}")

        with open(prompt_path, 'r', encoding='utf-8') as f:
            return f.read().strip()

    def _load_user_template(self) -> str:
        """載入 user message 模板"""
        template_path = self.project_root / self.config_dir / "prompts" / "user.txt"
        if not template_path.exists():
            raise FileNotFoundError(f"User template 不存在: {template_path}")

        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read().strip()

    def get_config(self, validate_api_key: bool = True) -> ConfigData:
        """獲取完整配置數據

        Args:
            validate_api_key: 是否驗證 API key，設為 False 可支援 --stats-only 等模式
        """
        # 可選的配置驗證
        if validate_api_key:
            self._validate_required_env_vars()

        # 創建配置對象
        config = ConfigData(
            # ChatGPT 配置 (結合環境變數和 YAML)
            chatgpt_model=self.yaml_config.get('chatgpt', {}).get('model', 'gpt-5-mini'),
            chatgpt_max_tokens=self.yaml_config.get('chatgpt', {}).get('max_completion_tokens', 8000),
            chatgpt_temperature=self.yaml_config.get('chatgpt', {}).get('temperature', 1.0),
            chatgpt_max_retries=self.yaml_config.get('chatgpt', {}).get('max_retries', 3),
            chatgpt_timeout=int(os.getenv('OPENAI_TIMEOUT', '120')),

            # 處理配置
            batch_size=self.yaml_config.get('processing', {}).get('batch_size', 50),
            enable_progress=self.yaml_config.get('processing', {}).get('enable_progress_callback', True),

            # 數據庫配置
            db_path=os.getenv('DB_PATH', '../phase16-url-collection/db/rss.db'),
            db_timeout=self.yaml_config.get('database', {}).get('connection_timeout', 30),
            db_max_retries=self.yaml_config.get('database', {}).get('max_retries', 3),

            # 日誌配置
            log_level=os.getenv('LOG_LEVEL', 'INFO'),
            log_dir=os.getenv('LOG_DIR', 'logs'),

            # 提示詞
            system_prompt=self.system_prompt,
            user_template=self.user_template
        )

        # 驗證配置值的合理性
        self._validate_config_values(config)

        return config

    def _validate_required_env_vars(self):
        """驗證必要的環境變數"""
        required_vars = ['OPENAI_API_KEY']
        missing_vars = []

        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)

        if missing_vars:
            raise ValueError(
                f"缺少必要的環境變數: {', '.join(missing_vars)}\n"
                f"請在 .env 文件中設置這些變數，或直接在環境中導出\n"
                f"範例: export OPENAI_API_KEY=your_api_key_here"
            )

    def _validate_config_values(self, config: ConfigData):
        """驗證配置值的合理性

        Args:
            config: 配置數據對象

        Raises:
            ValueError: 配置值不合理
        """
        validation_errors = []

        # 驗證批次大小
        if config.batch_size <= 0 or config.batch_size > 500:
            validation_errors.append(f"batch_size 應在 1-500 之間，當前值: {config.batch_size}")

        # 驗證溫度參數
        if config.chatgpt_temperature < 0 or config.chatgpt_temperature > 2:
            validation_errors.append(f"temperature 應在 0-2 之間，當前值: {config.chatgpt_temperature}")

        # 驗證 token 限制
        if config.chatgpt_max_tokens <= 0 or config.chatgpt_max_tokens > 16000:
            validation_errors.append(f"max_completion_tokens 應在 1-16000 之間，當前值: {config.chatgpt_max_tokens}")

        # 驗證超時設置
        if config.chatgpt_timeout <= 0 or config.chatgpt_timeout > 600:
            validation_errors.append(f"timeout 應在 1-600 秒之間，當前值: {config.chatgpt_timeout}")

        # 驗證重試次數
        if config.chatgpt_max_retries < 0 or config.chatgpt_max_retries > 10:
            validation_errors.append(f"max_retries 應在 0-10 之間，當前值: {config.chatgpt_max_retries}")

        # 驗證日誌等級
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if config.log_level.upper() not in valid_log_levels:
            validation_errors.append(f"log_level 應為 {valid_log_levels} 之一，當前值: {config.log_level}")

        # 驗證數據庫路徑（跳過測試環境）
        if not config.db_path:
            validation_errors.append("數據庫路徑不能為空")
        elif not config.db_path.startswith('/test/') and not Path(config.db_path).exists():
            validation_errors.append(f"數據庫文件不存在: {config.db_path}")

        # 驗證提示詞
        if not config.system_prompt or len(config.system_prompt.strip()) < 10:
            validation_errors.append("system_prompt 不能為空且應至少包含 10 個字符")

        if not config.user_template or '{articles}' not in config.user_template:
            validation_errors.append("user_template 必須包含 {articles} 占位符")

        # 如果有驗證錯誤，拋出異常
        if validation_errors:
            raise ValueError(
                "配置驗證失敗：\n" +
                "\n".join(f"  - {error}" for error in validation_errors) +
                "\n\n請檢查 .env 文件和 config/settings.yaml 的配置值"
            )

    def get_chatgpt_config(self) -> Dict[str, Any]:
        """獲取 ChatGPT API 配置"""
        config = self.get_config()
        return {
            'api_key': os.getenv('OPENAI_API_KEY'),
            'model': config.chatgpt_model,
            'max_completion_tokens': config.chatgpt_max_tokens,
            'temperature': config.chatgpt_temperature,
            'timeout': config.chatgpt_timeout,
            'max_retries': config.chatgpt_max_retries
        }

    def get_database_config(self) -> Dict[str, Any]:
        """獲取數據庫配置"""
        config = self.get_config()
        return {
            'db_path': config.db_path,
            'timeout': config.db_timeout,
            'max_retries': config.db_max_retries
        }

    def get_processing_config(self) -> Dict[str, Any]:
        """獲取處理配置"""
        config = self.get_config()
        return {
            'batch_size': config.batch_size,
            'enable_progress': config.enable_progress
        }