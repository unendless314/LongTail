"""
Tests for ConfigManager
测试配置管理器的功能
"""

import os
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, mock_open

# 添加 src 目录到 Python 路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from config_manager import ConfigManager


class TestConfigManager:
    """ConfigManager 测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 保存原始环境变量
        self.original_env = {}
        env_vars_to_clear = [
            'GEMINI_API_KEY', 'PHASE8_DB_PATH', 'DB_PATH',
            'GEMINI_MODEL', 'TIMEOUT_SECONDS', 'MAX_RETRIES',
            'OUTPUT_DIR', 'BATCH_SIZE', 'LOG_LEVEL', 'OPENAI_API_KEY', 'OPENAI_MODEL'
        ]
        for var in env_vars_to_clear:
            if var in os.environ:
                self.original_env[var] = os.environ[var]
            os.environ.pop(var, None)

    def teardown_method(self):
        """每个测试方法后的清理"""
        # 恢复原始环境变量
        for var, value in self.original_env.items():
            os.environ[var] = value

    def test_default_config_structure(self):
        """测试默认配置结构"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
""")
            f.flush()

            try:
                config_manager = ConfigManager(f.name)
                config = config_manager.get_all_config()

                # 检查主要配置节存在
                assert 'database' in config
                assert 'gemini' in config
                assert 'query' in config
                assert 'output' in config
                assert 'processing' in config

                # 检查默认值
                assert config['gemini']['model'] == 'gemini-2.5-flash'
                assert config['gemini']['timeout'] == 120
                assert config['gemini']['max_retries'] == 3
                assert config['query']['limit'] == 10

            finally:
                os.unlink(f.name)

    def test_env_variable_override(self):
        """测试环境变量覆盖配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: yaml_key
  timeout: 60
""")
            f.flush()

            # 设置环境变量
            os.environ['GEMINI_API_KEY'] = 'env_key'
            os.environ['TIMEOUT_SECONDS'] = '180'

            try:
                config_manager = ConfigManager(f.name)
                gemini_config = config_manager.get_gemini_config()

                # 环境变量应该覆盖 YAML 配置
                assert gemini_config['api_key'] == 'env_key'
                assert gemini_config['timeout'] == 180

            finally:
                os.unlink(f.name)

    @patch('config_manager.load_dotenv')
    def test_yaml_config_override_defaults(self, mock_load_dotenv):
        """测试 YAML 配置覆盖默认值"""
        mock_load_dotenv.return_value = None

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
  model: custom-model
  timeout: 240
query:
  limit: 50
  result: ["relevant", "uncertain"]
""")
            f.flush()

            try:
                config_manager = ConfigManager(f.name)
                config = config_manager.get_all_config()

                # YAML 配置应该覆盖默认值
                assert config['gemini']['model'] == 'custom-model'
                assert config['gemini']['timeout'] == 240
                assert config['query']['limit'] == 50
                assert config['query']['result'] == ["relevant", "uncertain"]

            finally:
                os.unlink(f.name)

    @patch('config_manager.load_dotenv')
    def test_config_validation_missing_api_key(self, mock_load_dotenv):
        """测试配置验证 - 缺少 API 密钥"""
        # Mock load_dotenv to do nothing
        mock_load_dotenv.return_value = None

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
query:
  limit: 10
""")
            f.flush()

            try:
                with pytest.raises(ValueError, match="GEMINI_API_KEY is required"):
                    ConfigManager(f.name)

            finally:
                os.unlink(f.name)

    @patch('config_manager.load_dotenv')
    def test_config_validation_invalid_timeout(self, mock_load_dotenv):
        """测试配置验证 - 无效的超时值"""
        mock_load_dotenv.return_value = None

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
  timeout: -10
""")
            f.flush()

            try:
                with pytest.raises(ValueError, match="Invalid timeout value"):
                    ConfigManager(f.name)

            finally:
                os.unlink(f.name)

    def test_missing_config_file(self):
        """测试配置文件不存在的情况"""
        with pytest.raises(FileNotFoundError):
            ConfigManager("nonexistent.yaml")

    def test_invalid_yaml_format(self):
        """测试无效的 YAML 格式"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
invalid: yaml: format: [
""")
            f.flush()

            try:
                with pytest.raises(Exception):  # yaml.YAMLError 或子类
                    ConfigManager(f.name)

            finally:
                os.unlink(f.name)

    @patch('config_manager.load_dotenv')
    def test_get_specific_configs(self, mock_load_dotenv):
        """测试获取特定配置节"""
        mock_load_dotenv.return_value = None

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
  model: test-model
query:
  limit: 25
  result: ["relevant"]
output:
  markdown_dir: custom/markdown
""")
            f.flush()

            try:
                config_manager = ConfigManager(f.name)

                # 测试各种配置获取方法
                gemini_config = config_manager.get_gemini_config()
                assert gemini_config['api_key'] == 'test_key'
                assert gemini_config['model'] == 'test-model'

                query_config = config_manager.get_query_config()
                assert query_config['limit'] == 25
                assert query_config['result'] == ["relevant"]

                output_config = config_manager.get_output_config()
                assert output_config['markdown_dir'] == 'custom/markdown'

                db_config = config_manager.get_database_config()
                assert 'path' in db_config

                processing_config = config_manager.get_processing_config()
                assert 'min_content_length' in processing_config

            finally:
                os.unlink(f.name)

    def test_runtime_config_override(self):
        """测试运行时配置覆盖"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
query:
  limit: 10
""")
            f.flush()

            try:
                config_manager = ConfigManager(f.name)

                # 运行时覆盖配置
                overrides = {
                    'query': {
                        'limit': 100,
                        'result': ['relevant', 'uncertain']
                    }
                }
                config_manager.override_config(overrides)

                query_config = config_manager.get_query_config()
                assert query_config['limit'] == 100
                assert query_config['result'] == ['relevant', 'uncertain']

            finally:
                os.unlink(f.name)

    def test_environment_variable_types(self):
        """测试环境变量类型转换"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
""")
            f.flush()

            # 设置各种类型的环境变量
            os.environ['TIMEOUT_SECONDS'] = '150'
            os.environ['MAX_RETRIES'] = '5'
            os.environ['BATCH_SIZE'] = '20'
            os.environ['LOG_LEVEL'] = 'debug'
            os.environ['OUTPUT_DIR'] = 'custom/output'

            try:
                config_manager = ConfigManager(f.name)
                config = config_manager.get_all_config()

                # 检查类型转换
                assert config['gemini']['timeout'] == 150
                assert config['gemini']['max_retries'] == 5
                assert config['processing']['batch_size'] == 20
                assert config['logging']['level'] == 'DEBUG'
                assert config['output']['markdown_dir'] == 'custom/output/markdown'

            finally:
                os.unlink(f.name)

    def test_invalid_environment_variable_types(self):
        """测试无效的环境变量类型转换"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("""
gemini:
  api_key: test_key
""")
            f.flush()

            # 设置无效的环境变量
            os.environ['TIMEOUT_SECONDS'] = 'invalid'
            os.environ['MAX_RETRIES'] = 'not_a_number'

            try:
                # 应该能够创建 ConfigManager，但会忽略无效的环境变量
                config_manager = ConfigManager(f.name)
                config = config_manager.get_all_config()

                # 应该使用默认值
                assert config['gemini']['timeout'] == 120
                assert config['gemini']['max_retries'] == 3

            finally:
                os.unlink(f.name)