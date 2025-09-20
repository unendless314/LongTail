"""
Phase 18 配置管理器

統一配置管理，支援多環境配置切換，包括：
- YAML 配置檔案載入
- 配置驗證和錯誤處理
- 環境變數整合
- 動態配置更新
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional

from .exceptions import ConfigError, ValidationError
from .data_models import APIConfig, PlatformConfig, LoggingConfig


class ConfigManager:
    """統一配置管理器

    負責載入、驗證和提供系統所有配置資訊
    """

    def __init__(self, config_path: str):
        """初始化配置管理器

        Args:
            config_path: 配置檔案路徑

        Raises:
            ConfigError: 配置檔案載入或驗證失敗
        """
        self.config_path = config_path
        self.config = self._load_config(config_path)
        self.validate_config()

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """載入 YAML 配置檔案

        Args:
            config_path: 配置檔案路徑

        Returns:
            Dict[str, Any]: 配置資料

        Raises:
            ConfigError: 檔案不存在或格式錯誤
        """
        config_file = Path(config_path)

        if not config_file.exists():
            raise ConfigError(
                f"配置檔案不存在: {config_path}",
                config_path=config_path
            )

        if not config_file.is_file():
            raise ConfigError(
                f"配置路徑不是檔案: {config_path}",
                config_path=config_path
            )

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            if config is None:
                raise ConfigError(
                    "配置檔案為空或格式錯誤",
                    config_path=config_path
                )

            if not isinstance(config, dict):
                raise ConfigError(
                    "配置檔案必須是 YAML 物件格式",
                    config_path=config_path
                )

            return config

        except yaml.YAMLError as e:
            raise ConfigError(
                f"YAML 格式錯誤: {e}",
                config_path=config_path
            )
        except Exception as e:
            raise ConfigError(
                f"載入配置檔案時發生錯誤: {e}",
                config_path=config_path
            )

    def validate_config(self) -> None:
        """驗證配置完整性

        Raises:
            ConfigError: 配置驗證失敗
        """
        required_sections = ['apis', 'platforms', 'input', 'output', 'logging']

        # 檢查必要的配置區塊
        for section in required_sections:
            if section not in self.config:
                raise ConfigError(
                    f"缺少必要的配置區塊: {section}",
                    config_path=self.config_path,
                    missing_key=section
                )

        # 驗證 APIs 配置
        self._validate_apis_config()

        # 驗證平台配置
        self._validate_platforms_config()

        # 驗證輸入輸出配置
        self._validate_io_config()

        # 驗證日誌配置
        self._validate_logging_config()

        # 檢查是否有啟用的 API 和平台
        self._validate_enabled_services()

    def _validate_apis_config(self) -> None:
        """驗證 API 配置"""
        apis_config = self.config['apis']

        if not isinstance(apis_config, dict):
            raise ConfigError(
                "apis 配置必須是物件格式",
                config_path=self.config_path,
                missing_key="apis"
            )

        supported_apis = ['gemini', 'chatgpt']
        for api_name in supported_apis:
            if api_name not in apis_config:
                raise ConfigError(
                    f"缺少 API 配置: {api_name}",
                    config_path=self.config_path,
                    missing_key=f"apis.{api_name}"
                )

            api_config = apis_config[api_name]
            required_fields = ['enabled', 'model', 'timeout', 'max_retries']

            for field in required_fields:
                if field not in api_config:
                    raise ConfigError(
                        f"API {api_name} 缺少必要欄位: {field}",
                        config_path=self.config_path,
                        missing_key=f"apis.{api_name}.{field}"
                    )

    def _validate_platforms_config(self) -> None:
        """驗證平台配置"""
        platforms_config = self.config['platforms']

        if not isinstance(platforms_config, dict):
            raise ConfigError(
                "platforms 配置必須是物件格式",
                config_path=self.config_path,
                missing_key="platforms"
            )

        if not platforms_config:
            raise ConfigError(
                "至少需要配置一個平台",
                config_path=self.config_path,
                missing_key="platforms"
            )

        for platform_name, platform_config in platforms_config.items():
            required_fields = ['system_prompt_file', 'enabled']

            for field in required_fields:
                if field not in platform_config:
                    raise ConfigError(
                        f"平台 {platform_name} 缺少必要欄位: {field}",
                        config_path=self.config_path,
                        missing_key=f"platforms.{platform_name}.{field}"
                    )

            # 解析並儲存 prompt 檔案的絕對路徑
            prompt_file = platform_config['system_prompt_file']
            if not Path(prompt_file).is_absolute():
                # 相對路徑：智能解析
                config_path = Path(self.config_path)
                if config_path.parent.name == 'config':
                    # 正式環境：配置檔案在 config/ 目錄中，解析到專案根目錄
                    project_root = config_path.parent.parent
                    prompt_path = project_root / prompt_file
                else:
                    # 測試環境或其他：相對於配置檔案目錄解析
                    prompt_path = config_path.parent / prompt_file
            else:
                # 絕對路徑：直接使用
                prompt_path = Path(prompt_file)

            # 儲存解析後的絕對路徑到配置中
            platform_config['system_prompt_file'] = str(prompt_path.resolve())

            # 檢查 prompt 檔案是否存在（如果平台已啟用）
            if platform_config.get('enabled', False):
                if not prompt_path.exists():
                    raise ConfigError(
                        f"平台 {platform_name} 的 prompt 檔案不存在: {prompt_path}",
                        config_path=self.config_path
                    )

    def _validate_io_config(self) -> None:
        """驗證輸入輸出配置"""
        # 驗證輸入配置
        input_config = self.config['input']
        if 'folder_path' not in input_config:
            raise ConfigError(
                "缺少輸入資料夾配置",
                config_path=self.config_path,
                missing_key="input.folder_path"
            )

        # 驗證輸出配置
        output_config = self.config['output']
        required_output_fields = ['base_path', 'file_format']

        for field in required_output_fields:
            if field not in output_config:
                raise ConfigError(
                    f"缺少輸出配置欄位: {field}",
                    config_path=self.config_path,
                    missing_key=f"output.{field}"
                )

    def _validate_logging_config(self) -> None:
        """驗證日誌配置"""
        logging_config = self.config['logging']
        required_fields = ['level', 'file_enabled', 'file_path']

        for field in required_fields:
            if field not in logging_config:
                raise ConfigError(
                    f"缺少日誌配置欄位: {field}",
                    config_path=self.config_path,
                    missing_key=f"logging.{field}"
                )

        # 驗證日誌級別
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        level = logging_config['level'].upper()
        if level not in valid_levels:
            raise ConfigError(
                f"無效的日誌級別: {level}，支援的級別: {', '.join(valid_levels)}",
                config_path=self.config_path
            )

    def _validate_enabled_services(self) -> None:
        """驗證是否有啟用的服務"""
        # 檢查是否有啟用的 API
        enabled_apis = self.get_enabled_apis()
        if not enabled_apis:
            raise ConfigError(
                "至少需要啟用一個 API 提供者",
                config_path=self.config_path
            )

        # 檢查是否有啟用的平台
        enabled_platforms = self.get_enabled_platforms()
        if not enabled_platforms:
            raise ConfigError(
                "至少需要啟用一個平台",
                config_path=self.config_path
            )

    # 配置取得方法
    def get_api_config(self) -> Dict[str, Any]:
        """取得 API 配置"""
        return self.config['apis']

    def get_platform_config(self) -> Dict[str, Any]:
        """取得平台配置"""
        return self.config['platforms']

    def get_input_config(self) -> Dict[str, Any]:
        """取得輸入配置"""
        return self.config['input']

    def get_output_config(self) -> Dict[str, Any]:
        """取得輸出配置"""
        return self.config['output']

    def get_logging_config(self) -> LoggingConfig:
        """取得日誌配置"""
        return LoggingConfig.from_dict(self.config['logging'])

    def get_gemini_config(self) -> APIConfig:
        """取得 Gemini API 配置"""
        return APIConfig.from_dict(self.config['apis']['gemini'])

    def get_chatgpt_config(self) -> APIConfig:
        """取得 ChatGPT API 配置"""
        return APIConfig.from_dict(self.config['apis']['chatgpt'])

    def get_platform_config_obj(self, platform_name: str) -> PlatformConfig:
        """取得特定平台的配置物件

        Args:
            platform_name: 平台名稱

        Returns:
            PlatformConfig: 平台配置物件

        Raises:
            ConfigError: 平台不存在
        """
        if platform_name not in self.config['platforms']:
            raise ConfigError(
                f"平台配置不存在: {platform_name}",
                config_path=self.config_path
            )

        return PlatformConfig.from_dict(self.config['platforms'][platform_name])

    # 便利方法
    def get_enabled_apis(self) -> List[str]:
        """取得已啟用的 API 提供者列表"""
        enabled = []
        for api_name, api_config in self.config['apis'].items():
            if api_config.get('enabled', False):
                enabled.append(api_name)
        return enabled

    def get_enabled_platforms(self) -> List[str]:
        """取得已啟用的平台列表"""
        enabled = []
        for platform_name, platform_config in self.config['platforms'].items():
            if platform_config.get('enabled', False):
                enabled.append(platform_name)
        return enabled

    def is_api_enabled(self, api_name: str) -> bool:
        """檢查特定 API 是否已啟用"""
        return (api_name in self.config['apis'] and
                self.config['apis'][api_name].get('enabled', False))

    def is_platform_enabled(self, platform_name: str) -> bool:
        """檢查特定平台是否已啟用"""
        return (platform_name in self.config['platforms'] and
                self.config['platforms'][platform_name].get('enabled', False))

    def get_api_key(self, api_name: str) -> str:
        """從環境變數取得 API key

        Args:
            api_name: API 名稱 ('gemini' 或 'chatgpt')

        Returns:
            str: API key

        Raises:
            ConfigError: API key 未設定
        """
        env_var_map = {
            'gemini': 'GEMINI_API_KEY',
            'chatgpt': 'OPENAI_API_KEY'
        }

        if api_name not in env_var_map:
            raise ConfigError(f"不支援的 API: {api_name}")

        env_var = env_var_map[api_name]
        api_key = os.getenv(env_var)

        if not api_key:
            raise ConfigError(
                f"環境變數 {env_var} 未設定",
                config_path=self.config_path,
                missing_key=env_var
            )

        return api_key

    def reload_config(self) -> None:
        """重新載入配置檔案"""
        self.config = self._load_config(self.config_path)
        self.validate_config()

    def get_config_summary(self) -> str:
        """取得配置摘要"""
        enabled_apis = self.get_enabled_apis()
        enabled_platforms = self.get_enabled_platforms()

        return (
            f"配置摘要 - "
            f"檔案: {self.config_path}, "
            f"啟用API: {', '.join(enabled_apis)}, "
            f"啟用平台: {', '.join(enabled_platforms)}, "
            f"輸入: {self.get_input_config()['folder_path']}, "
            f"輸出: {self.get_output_config()['base_path']}"
        )