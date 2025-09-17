# tests/test_config.py - 配置管理系統測試

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from src.config import ConfigManager, ConfigError, load_config


class TestConfigManager:
    """配置管理器測試類"""

    def test_load_default_config(self):
        """測試載入預設配置"""
        config_manager = ConfigManager()
        config = config_manager.load()

        # 檢查基本配置
        assert config.llm_model is not None
        assert config.llm_temperature >= 0
        assert config.llm_max_tokens > 0
        assert len(config.required_fields) > 0
        assert "summary" in config.required_fields
        assert "keywords" in config.required_fields

    def test_invalid_config_path(self):
        """測試不存在的配置文件路徑"""
        config_manager = ConfigManager("nonexistent.yaml")

        with pytest.raises(ConfigError) as exc_info:
            config_manager.load()

        assert "配置文件不存在" in str(exc_info.value)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-api-key"})
    def test_get_openai_api_key(self):
        """測試獲取 API Key"""
        config_manager = ConfigManager()
        api_key = config_manager.get_openai_api_key()
        assert api_key == "test-api-key"

    def test_get_openai_api_key_missing(self):
        """測試缺少 API Key 的情況"""
        # 使用 patch 來模擬沒有 API key 的情況
        with patch('os.getenv') as mock_getenv:
            mock_getenv.return_value = None
            config_manager = ConfigManager()

            with pytest.raises(ConfigError) as exc_info:
                config_manager.get_openai_api_key()

            assert "OPENAI_API_KEY" in str(exc_info.value)

    def test_ensure_directories(self):
        """測試目錄創建功能"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            test_output_dir = temp_path / "test_output"

            # 創建臨時配置
            config_manager = ConfigManager()

            try:
                config = config_manager.load()
                config.output_dir = str(test_output_dir)
                config_manager.system_config = config
                config_manager.ensure_directories()

                assert test_output_dir.exists()
            except FileNotFoundError:
                # 如果配置文件不存在，跳過測試
                pytest.skip("配置文件不存在，跳過目錄測試")


if __name__ == "__main__":
    pytest.main([__file__])