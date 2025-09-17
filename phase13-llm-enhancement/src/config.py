# src/config.py - Phase 13 配置管理系統

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from .data_types import SystemConfig


class ConfigError(Exception):
    """配置錯誤異常"""
    pass


class ConfigManager:
    """配置管理器"""

    DEFAULT_CONFIG_PATH = "config/settings.yaml"

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路徑，預設為 "config/settings.yaml"
        """
        self.config_path = Path(config_path or self.DEFAULT_CONFIG_PATH)
        self.config_data: Optional[Dict[str, Any]] = None
        self.system_config: Optional[SystemConfig] = None

        # 載入環境變數
        load_dotenv()

    def load(self) -> SystemConfig:
        """
        載入並解析配置文件

        Returns:
            SystemConfig: 系統配置對象

        Raises:
            ConfigError: 配置文件不存在、格式錯誤或必要欄位缺失
        """
        try:
            # 檢查配置文件是否存在
            if not self.config_path.exists():
                raise ConfigError(f"配置文件不存在: {self.config_path}")

            # 讀取 YAML 配置
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = yaml.safe_load(f)

            # 驗證配置結構
            self._validate_config()

            # 轉換為 SystemConfig 對象
            self.system_config = self._build_system_config()

            return self.system_config

        except yaml.YAMLError as e:
            raise ConfigError(f"YAML 配置文件格式錯誤: {e}")
        except Exception as e:
            raise ConfigError(f"載入配置失敗: {e}")

    def _validate_config(self):
        """驗證配置文件結構"""
        if not isinstance(self.config_data, dict):
            raise ConfigError("配置文件格式錯誤：根層級應為字典")

        # 檢查必要的頂層鍵
        required_sections = ["llm", "processing", "yaml_fields", "paths", "output_format"]
        for section in required_sections:
            if section not in self.config_data:
                raise ConfigError(f"配置文件缺少必要區段: {section}")

        # 檢查 LLM 配置
        llm_config = self.config_data["llm"]
        required_llm_fields = ["model", "temperature", "max_completion_tokens", "timeout"]
        for field in required_llm_fields:
            if field not in llm_config:
                raise ConfigError(f"LLM 配置缺少必要欄位: {field}")

        # 檢查路徑配置
        paths_config = self.config_data["paths"]
        required_path_fields = ["input_dir", "output_dir", "prompt_template"]
        for field in required_path_fields:
            if field not in paths_config:
                raise ConfigError(f"路徑配置缺少必要欄位: {field}")

        # 檢查 prompt 模板文件是否存在
        prompt_template_path = Path(paths_config["prompt_template"])
        if not prompt_template_path.exists():
            raise ConfigError(f"Prompt 模板文件不存在: {prompt_template_path}")

    def _build_system_config(self) -> SystemConfig:
        """構建 SystemConfig 對象"""
        llm_config = self.config_data["llm"]
        processing_config = self.config_data["processing"]
        yaml_fields_config = self.config_data["yaml_fields"]
        paths_config = self.config_data["paths"]
        output_config = self.config_data["output_format"]

        return SystemConfig(
            # LLM 設定
            llm_model=llm_config["model"],
            llm_temperature=float(llm_config["temperature"]),
            llm_max_tokens=int(llm_config["max_completion_tokens"]),
            llm_timeout=int(llm_config["timeout"]),

            # 處理選項
            extract_only=bool(processing_config.get("extract_only", False)),
            generate_csv=bool(processing_config.get("generate_csv", False)),

            # YAML 欄位配置
            required_fields=list(yaml_fields_config.get("required", ["summary", "keywords"])),

            # 路徑配置
            input_dir=paths_config["input_dir"],
            output_dir=paths_config["output_dir"],
            prompt_template=paths_config["prompt_template"],

            # 輸出格式配置
            report_filename=output_config.get("report_filename", "report.md"),
            overview_filename=output_config.get("overview_filename", "overview.json"),
            overview_csv_filename=output_config.get("overview_csv_filename", "overview.csv")
        )

    def get_openai_api_key(self) -> str:
        """
        獲取 OpenAI API Key

        Returns:
            str: API Key

        Raises:
            ConfigError: API Key 未設定
        """
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ConfigError(
                "OPENAI_API_KEY 環境變數未設定。\n"
                "請在 .env 文件中設定或使用: export OPENAI_API_KEY=your_key_here"
            )
        return api_key

    def get_openai_base_url(self) -> Optional[str]:
        """獲取自定義 OpenAI API Base URL（可選）"""
        return os.getenv("OPENAI_API_BASE")

    def get_openai_org_id(self) -> Optional[str]:
        """獲取 OpenAI Organization ID（可選）"""
        return os.getenv("OPENAI_ORG_ID")

    def ensure_directories(self, input_dir_override: Optional[str] = None):
        """
        確保必要目錄存在

        Args:
            input_dir_override: CLI 指定的輸入目錄覆蓋，如果提供則驗證此目錄而非配置文件中的預設目錄
        """
        if not self.system_config:
            raise ConfigError("配置未載入，請先調用 load() 方法")

        # 創建輸出目錄（如果不存在）
        output_dir = Path(self.system_config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # 檢查輸入目錄是否存在（使用 CLI 覆蓋或配置預設值）
        input_dir_to_check = input_dir_override or self.system_config.input_dir
        input_dir = Path(input_dir_to_check)
        if not input_dir.exists():
            raise ConfigError(f"輸入目錄不存在: {input_dir}")


def load_config(config_path: Optional[str] = None) -> SystemConfig:
    """
    便捷函數：載入配置

    Args:
        config_path: 配置文件路徑

    Returns:
        SystemConfig: 系統配置對象

    Raises:
        ConfigError: 配置載入失敗
    """
    manager = ConfigManager(config_path)
    config = manager.load()
    manager.ensure_directories()
    return config


def get_api_credentials() -> tuple[str, Optional[str], Optional[str]]:
    """
    便捷函數：獲取 API 憑證

    Returns:
        tuple: (api_key, base_url, org_id)

    Raises:
        ConfigError: API Key 未設定
    """
    manager = ConfigManager()
    api_key = manager.get_openai_api_key()
    base_url = manager.get_openai_base_url()
    org_id = manager.get_openai_org_id()
    return api_key, base_url, org_id