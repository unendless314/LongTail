"""
ConfigManager 單元測試（修復版）

修復問題：
1. 將 fixtures 移到模組級別，解決作用域問題
2. 使用配置驅動的 prompt 檔案創建，而不是硬編碼檔案名稱
3. 修復路徑驗證相對於配置檔案位置的問題
"""

import os
import pytest
import tempfile
import yaml
from pathlib import Path

from src.config_manager import ConfigManager
from src.exceptions import ConfigError
from src.data_models import APIConfig, PlatformConfig, LoggingConfig


@pytest.fixture
def valid_config_data():
    """有效的配置資料"""
    return {
        'apis': {
            'gemini': {
                'enabled': True,
                'model': 'gemini-2.5-flash',
                'timeout': 120,
                'max_retries': 3
            },
            'chatgpt': {
                'enabled': True,
                'model': 'gpt-5-mini',
                'timeout': 120,
                'max_retries': 3,
                'web_search_enabled': True
            }
        },
        'platforms': {
            'Twitter': {
                'system_prompt_file': 'prompts/twitter_master.txt',  # 相對於配置檔案的路徑
                'enabled': True
            },
            'LinkedIn': {
                'system_prompt_file': 'prompts/linkedin_master.txt',  # 相對於配置檔案的路徑
                'enabled': False
            }
        },
        'input': {
            'folder_path': 'data/input'
        },
        'output': {
            'base_path': 'data/output',
            'file_format': '{article_id}_{platform}.md'
        },
        'logging': {
            'level': 'INFO',
            'file_enabled': True,
            'file_path': 'logs/test.log'
        }
    }


@pytest.fixture
def temp_config_file(valid_config_data):
    """創建臨時配置檔案和對應的 prompt 檔案（配置驅動）"""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir_path = Path(temp_dir)

        # 創建配置檔案
        config_file = temp_dir_path / 'test_config.yaml'
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(valid_config_data, f)

        # 根據配置中的 prompt 檔案路徑創建對應的檔案
        created_prompt_files = []
        for platform_name, platform_config in valid_config_data['platforms'].items():
            prompt_file_path = platform_config['system_prompt_file']

            # 解析相對於配置檔案的 prompt 檔案路徑
            if not Path(prompt_file_path).is_absolute():
                full_prompt_path = temp_dir_path / prompt_file_path
            else:
                full_prompt_path = Path(prompt_file_path)

            # 確保目錄存在
            full_prompt_path.parent.mkdir(parents=True, exist_ok=True)

            # 創建 prompt 檔案
            full_prompt_path.write_text(f"Test prompt content for {platform_name}")
            created_prompt_files.append(full_prompt_path)

        yield str(config_file)

        # 清理會由 TemporaryDirectory 自動處理


class TestConfigManager:
    """ConfigManager 測試類別"""

    def test_load_valid_config(self, temp_config_file):
        """測試載入有效配置檔案"""
        config_manager = ConfigManager(temp_config_file)

        assert config_manager.config_path == temp_config_file
        assert isinstance(config_manager.config, dict)
        assert 'apis' in config_manager.config
        assert 'platforms' in config_manager.config

    def test_file_not_found(self):
        """測試檔案不存在的情況"""
        with pytest.raises(ConfigError) as exc_info:
            ConfigManager('nonexistent_config.yaml')

        assert "配置檔案不存在" in str(exc_info.value)
        assert exc_info.value.config_path == 'nonexistent_config.yaml'

    def test_invalid_yaml_format(self):
        """測試無效的 YAML 格式"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: [\n")
            temp_path = f.name

        try:
            with pytest.raises(ConfigError) as exc_info:
                ConfigManager(temp_path)

            assert "YAML 格式錯誤" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_empty_config_file(self):
        """測試空配置檔案"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("")
            temp_path = f.name

        try:
            with pytest.raises(ConfigError) as exc_info:
                ConfigManager(temp_path)

            assert "配置檔案為空或格式錯誤" in str(exc_info.value)
        finally:
            os.unlink(temp_path)

    def test_missing_required_sections(self, valid_config_data):
        """測試缺少必要配置區塊"""
        # 移除必要的區塊
        del valid_config_data['apis']

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(valid_config_data, f)
            temp_path = f.name

        try:
            with pytest.raises(ConfigError) as exc_info:
                ConfigManager(temp_path)

            assert "缺少必要的配置區塊: apis" in str(exc_info.value)
            assert exc_info.value.missing_key == "apis"
        finally:
            os.unlink(temp_path)

    def test_get_config_objects(self, temp_config_file):
        """測試取得配置物件"""
        config_manager = ConfigManager(temp_config_file)

        # 測試 API 配置物件
        gemini_config = config_manager.get_gemini_config()
        assert isinstance(gemini_config, APIConfig)
        assert gemini_config.enabled is True
        assert gemini_config.model == 'gemini-2.5-flash'

        chatgpt_config = config_manager.get_chatgpt_config()
        assert isinstance(chatgpt_config, APIConfig)
        assert chatgpt_config.web_search_enabled is True

        # 測試平台配置物件
        twitter_config = config_manager.get_platform_config_obj('Twitter')
        assert isinstance(twitter_config, PlatformConfig)
        assert twitter_config.enabled is True

        # 測試日誌配置物件
        logging_config = config_manager.get_logging_config()
        assert isinstance(logging_config, LoggingConfig)
        assert logging_config.level == 'INFO'

    def test_get_enabled_services(self, temp_config_file):
        """測試取得已啟用的服務"""
        config_manager = ConfigManager(temp_config_file)

        enabled_apis = config_manager.get_enabled_apis()
        assert 'gemini' in enabled_apis
        assert 'chatgpt' in enabled_apis

        enabled_platforms = config_manager.get_enabled_platforms()
        assert 'Twitter' in enabled_platforms
        assert 'LinkedIn' not in enabled_platforms  # 設為 disabled

    def test_config_summary(self, temp_config_file):
        """測試配置摘要"""
        config_manager = ConfigManager(temp_config_file)
        summary = config_manager.get_config_summary()

        assert temp_config_file in summary
        assert 'gemini' in summary
        assert 'chatgpt' in summary
        assert 'Twitter' in summary


class TestConfigValidation:
    """配置驗證專項測試"""

    def test_prompt_file_validation_with_config_relative_path(self, valid_config_data):
        """測試 prompt 檔案驗證（使用配置中的路徑）"""
        # 修改配置，使用一個不存在的 prompt 檔案
        valid_config_data['platforms']['Twitter']['system_prompt_file'] = 'prompts/nonexistent_prompt.txt'

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir_path = Path(temp_dir)

            # 創建配置檔案
            config_file = temp_dir_path / 'test_config.yaml'
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(valid_config_data, f)

            # 不創建 prompt 檔案，應該報錯
            with pytest.raises(ConfigError) as exc_info:
                ConfigManager(str(config_file))

            assert "prompt 檔案不存在" in str(exc_info.value)

    def test_disabled_platform_prompt_validation(self, valid_config_data):
        """測試已停用平台的 prompt 檔案不需要驗證"""
        # 停用平台並設定不存在的 prompt 檔案
        valid_config_data['platforms']['LinkedIn']['enabled'] = False
        valid_config_data['platforms']['LinkedIn']['system_prompt_file'] = 'prompts/nonexistent_prompt.txt'

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir_path = Path(temp_dir)

            # 創建配置檔案
            config_file = temp_dir_path / 'test_config.yaml'
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(valid_config_data, f)

            # 只創建 Twitter 的 prompt 檔案（已啟用的平台）
            twitter_prompt_path = temp_dir_path / valid_config_data['platforms']['Twitter']['system_prompt_file']
            twitter_prompt_path.parent.mkdir(parents=True, exist_ok=True)
            twitter_prompt_path.write_text("Test prompt for Twitter")

            # 應該不會拋出異常，因為 LinkedIn 平台已停用
            config_manager = ConfigManager(str(config_file))
            assert config_manager.is_platform_enabled('LinkedIn') is False
            assert config_manager.is_platform_enabled('Twitter') is True

    def test_absolute_prompt_path(self, valid_config_data):
        """測試絕對路徑的 prompt 檔案"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir_path = Path(temp_dir)

            # 創建一個絕對路徑的 prompt 檔案
            abs_prompt_file = temp_dir_path / 'absolute_prompt.txt'
            abs_prompt_file.write_text("Absolute path prompt content")

            # 修改配置使用絕對路徑
            valid_config_data['platforms']['Twitter']['system_prompt_file'] = str(abs_prompt_file)

            # 創建配置檔案
            config_file = temp_dir_path / 'test_config.yaml'
            with open(config_file, 'w', encoding='utf-8') as f:
                yaml.dump(valid_config_data, f)

            # 應該能正常載入
            config_manager = ConfigManager(str(config_file))
            assert config_manager.is_platform_enabled('Twitter') is True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])