"""
Twitter 自動排程發文系統 - 配置管理模組

功能：
- 載入 YAML 配置檔案
- 讀取環境變數
- 驗證 Twitter API 憑證
- 提供路徑管理和格式過濾介面
"""

import os
import yaml
import pytz
from typing import Dict, List, Optional, Union
from dotenv import load_dotenv


class ConfigError(Exception):
    """配置相關錯誤"""
    pass


class Config:
    """配置管理類別"""

    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化配置管理器

        Args:
            config_path: 配置檔案路徑，預設為 config.yaml
        """
        self.config_path = config_path
        self.config_data = {}

        # 載入配置
        self._load_env_variables()
        self._load_yaml_config()
        self._set_defaults()

    def _load_env_variables(self):
        """載入環境變數"""
        # 載入 .env 檔案
        load_dotenv()

        # Twitter API 憑證
        self.bearer_token = os.getenv('BEARER_TOKEN')
        self.consumer_key = os.getenv('CONSUMER_KEY')
        self.consumer_secret = os.getenv('CONSUMER_SECRET')
        self.access_token = os.getenv('ACCESS_TOKEN')
        self.access_token_secret = os.getenv('ACCESS_TOKEN_SECRET')

        # 日誌設定 (環境變數優先)
        self.env_log_level = os.getenv('LOG_LEVEL')

    def _load_yaml_config(self):
        """載入 YAML 配置檔案"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self.config_data = yaml.safe_load(file) or {}
        except FileNotFoundError:
            raise ConfigError(f"配置檔案不存在: {self.config_path}")
        except yaml.YAMLError as e:
            raise ConfigError(f"YAML 配置檔案格式錯誤: {e}")

    def _set_defaults(self):
        """設置預設值"""
        # 確保所有必要的配置項目都有預設值
        default_config = {
            'input_format': 'both',
            'paths': {
                'posts_csv': 'posts/csv',
                'posts_json': 'posts/json',
                'images': 'images',
                'logs': 'logs'
            },
            'posting': {
                'post_interval': 60,
                'timezone': 'Asia/Taipei'
            },
            'api': {
                'retry_attempts': 3,
                'retry_delay': 60,
                'timeout': 30
            },
            'logging': {
                'level': 'INFO',
                'retention_days': 7,
                'auto_cleanup': True
            },
            'file_processing': {
                'delete_after_post': False,
                'backup_processed': True,
                'backup_folder': 'processed'
            }
        }

        # 遞迴合併預設值和載入的配置
        self.config_data = self._merge_configs(default_config, self.config_data)

    def _merge_configs(self, default: Dict, loaded: Dict) -> Dict:
        """遞迴合併配置字典"""
        result = default.copy()
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result

    def validate_credentials(self) -> bool:
        """
        檢查 Twitter API 憑證完整性

        Returns:
            bool: 憑證是否完整

        Raises:
            ConfigError: 憑證不完整時拋出錯誤
        """
        required_credentials = {
            'BEARER_TOKEN': self.bearer_token,
            'CONSUMER_KEY': self.consumer_key,
            'CONSUMER_SECRET': self.consumer_secret,
            'ACCESS_TOKEN': self.access_token,
            'ACCESS_TOKEN_SECRET': self.access_token_secret
        }

        missing_credentials = [
            name for name, value in required_credentials.items()
            if not value or value.strip() == '' or 'your_' in value.lower()
        ]

        if missing_credentials:
            raise ConfigError(
                f"缺少必要的 Twitter API 憑證: {', '.join(missing_credentials)}\\n"
                f"請檢查 .env 檔案或環境變數設定"
            )

        return True

    def get_paths(self) -> Dict[str, str]:
        """
        返回所有路徑配置

        Returns:
            Dict[str, str]: 路徑配置字典
        """
        return self.config_data.get('paths', {})

    def get_input_format(self) -> str:
        """
        取得輸入格式設定

        Returns:
            str: 'csv', 'json', 或 'both'
        """
        return self.config_data.get('input_format', 'both')

    def get_supported_extensions(self) -> List[str]:
        """
        根據 input_format 設定返回支援的檔案副檔名

        Returns:
            List[str]: 支援的副檔名列表
        """
        input_format = self.get_input_format()

        if input_format == 'csv':
            return ['.csv']
        elif input_format == 'json':
            return ['.json']
        else:  # both
            return ['.csv', '.json']

    def get_posting_config(self) -> Dict[str, Union[int, str]]:
        """
        取得發文相關配置

        Returns:
            Dict: 發文配置
        """
        return self.config_data.get('posting', {})

    def get_timezone(self) -> pytz.BaseTzInfo:
        """
        取得時區物件

        Returns:
            pytz.BaseTzInfo: 時區物件
        """
        timezone_name = self.config_data.get('posting', {}).get('timezone', 'Asia/Taipei')
        try:
            return pytz.timezone(timezone_name)
        except pytz.exceptions.UnknownTimeZoneError:
            # 如果時區不存在，預設使用台北時區
            return pytz.timezone('Asia/Taipei')

    def get_api_config(self) -> Dict[str, int]:
        """
        取得 API 相關配置

        Returns:
            Dict: API 配置
        """
        return self.config_data.get('api', {})

    def get_logging_config(self) -> Dict[str, Union[str, int, bool]]:
        """
        取得日誌相關配置

        Returns:
            Dict: 日誌配置
        """
        logging_config = self.config_data.get('logging', {})

        # 環境變數優先
        if self.env_log_level:
            logging_config['level'] = self.env_log_level

        return logging_config

    def get_file_processing_config(self) -> Dict[str, Union[str, bool]]:
        """
        取得檔案處理相關配置

        Returns:
            Dict: 檔案處理配置
        """
        return self.config_data.get('file_processing', {})

    def get_twitter_credentials(self) -> Dict[str, str]:
        """
        取得 Twitter API 憑證

        Returns:
            Dict[str, str]: 憑證字典
        """
        return {
            'bearer_token': self.bearer_token,
            'consumer_key': self.consumer_key,
            'consumer_secret': self.consumer_secret,
            'access_token': self.access_token,
            'access_token_secret': self.access_token_secret
        }

    def __str__(self) -> str:
        """字串表示（隱藏敏感資訊）"""
        return f"Config(input_format={self.get_input_format()}, timezone={self.get_timezone()})"

    def __repr__(self) -> str:
        """詳細字串表示"""
        return self.__str__()


def load_config(config_path: str = "config.yaml") -> Config:
    """
    載入配置的便利函數

    Args:
        config_path: 配置檔案路徑

    Returns:
        Config: 配置物件
    """
    return Config(config_path)


if __name__ == "__main__":
    # 測試配置載入
    try:
        config = load_config()
        print("✅ 配置載入成功")
        print(f"輸入格式: {config.get_input_format()}")
        print(f"支援副檔名: {config.get_supported_extensions()}")
        print(f"時區: {config.get_timezone()}")

        # 測試憑證驗證
        config.validate_credentials()
        print("✅ Twitter API 憑證驗證通過")

    except ConfigError as e:
        print(f"❌ 配置錯誤: {e}")
    except Exception as e:
        print(f"❌ 未預期錯誤: {e}")