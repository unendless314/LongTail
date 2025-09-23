"""
API 客戶端單元測試

測試 GeminiClient, ChatGPTClient 和 APIManager 的功能：
- API 調用和回應處理
- 錯誤處理和重試機制
- Token 使用統計
- 配置管理
- 統一接口
"""

import os
import pytest
import asyncio
import tempfile
import yaml
from unittest.mock import Mock, patch, AsyncMock
from pathlib import Path

from src.config_manager import ConfigManager
from src.api_manager import APIManager
from src.clients.gemini_client import GeminiClient
from src.clients.chatgpt_client import ChatGPTClient
from src.data_models import APIResponse, TokenUsage
from src.exceptions import ConfigError, APIError


@pytest.fixture
def api_config():
    """API 配置資料"""
    return {
        'gemini': {
            'enabled': True,
            'model': 'gemini-2.5-flash',
            'timeout': 120,
            'max_retries': 3,
            'web_search_enabled': True
        },
        'chatgpt': {
            'enabled': True,
            'model': 'gpt-5-mini',
            'timeout': 120,
            'max_retries': 3,
            'web_search_enabled': True
        }
    }


@pytest.fixture
def temp_config_with_apis(api_config):
    """創建包含 API 配置的臨時配置檔案"""
    config_data = {
        'apis': api_config,
        'platforms': {
            'Twitter': {
                'system_prompt_file': 'prompts/twitter_master.txt',
                'enabled': True
            }
        },
        'input': {'folder_path': 'data/input'},
        'output': {'base_path': 'data/output', 'file_format': '{article_id}_{platform}.md'},
        'logging': {'level': 'INFO', 'file_enabled': False, 'file_path': 'logs/test.log'}
    }

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir_path = Path(temp_dir)

        # 創建配置檔案
        config_file = temp_dir_path / 'test_config.yaml'
        with open(config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_data, f)

        # 創建 prompt 檔案
        twitter_prompt_path = temp_dir_path / 'prompts' / 'twitter_master.txt'
        twitter_prompt_path.parent.mkdir(parents=True, exist_ok=True)
        twitter_prompt_path.write_text("Test Twitter prompt: {article_content}")

        yield str(config_file)


@pytest.fixture
def mock_environment_vars():
    """Mock 環境變數"""
    with patch.dict(os.environ, {
        'GEMINI_API_KEY': 'test_gemini_key',
        'OPENAI_API_KEY': 'test_openai_key'
    }):
        yield


class TestGeminiClient:
    """GeminiClient 測試"""

    @patch('src.clients.gemini_client.genai')
    def test_init_success(self, mock_genai, api_config, mock_environment_vars):
        """測試 GeminiClient 初始化成功"""
        mock_client = Mock()
        mock_genai.Client.return_value = mock_client

        client = GeminiClient(api_config['gemini'])

        assert client.model_name == 'gemini-2.5-flash'
        assert client.timeout == 120
        assert client.max_retries == 3
        assert client.web_search_enabled is True
        assert client.api_key == 'test_gemini_key'
        mock_genai.Client.assert_called_once_with(api_key='test_gemini_key')

    def test_init_missing_api_key(self, api_config):
        """測試缺少 API key 的情況"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ConfigError) as exc_info:
                GeminiClient(api_config['gemini'])
            assert "GEMINI_API_KEY" in str(exc_info.value)

    @patch('src.clients.gemini_client.genai', None)
    @patch('src.clients.gemini_client.types', None)
    def test_init_missing_library(self, api_config, mock_environment_vars):
        """測試缺少 google-genai 函式庫"""
        with pytest.raises(ConfigError) as exc_info:
            GeminiClient(api_config['gemini'])
        assert "google-genai library not installed" in str(exc_info.value)

    @patch('src.clients.gemini_client.genai')
    @patch('src.clients.gemini_client.types')
    @pytest.mark.asyncio
    async def test_generate_content_success(self, mock_types, mock_genai, api_config, mock_environment_vars):
        """測試成功生成內容"""
        # Mock Gemini API response
        mock_response = Mock()
        mock_response.text = "Generated content from Gemini"
        mock_response.usage_metadata = Mock()
        mock_response.usage_metadata.prompt_token_count = 100
        mock_response.usage_metadata.candidates_token_count = 200
        mock_response.usage_metadata.total_token_count = 300

        # Mock client.models.generate_content
        mock_client = Mock()
        mock_client.models.generate_content = Mock(return_value=mock_response)
        mock_genai.Client.return_value = mock_client

        # Mock types for configuration
        mock_config = Mock()
        mock_types.GenerateContentConfig.return_value = mock_config

        client = GeminiClient(api_config['gemini'])
        response = await client.generate_content("Test system prompt", "Test user message")

        assert response.success is True
        assert response.provider == "gemini"
        assert response.content == "Generated content from Gemini"
        assert response.token_usage.input_tokens == 100
        assert response.token_usage.output_tokens == 200
        assert response.token_usage.total_tokens == 300
        assert response.processing_time > 0

    @patch('src.clients.gemini_client.genai')
    @patch('src.clients.gemini_client.types')
    @pytest.mark.asyncio
    async def test_generate_content_retry_mechanism(self, mock_types, mock_genai, api_config, mock_environment_vars):
        """測試重試機制"""
        # Mock 前兩次失敗，第三次成功
        mock_client = Mock()
        side_effects = [
            Exception("Rate limit exceeded"),
            Exception("Temporary error"),
            Mock(text="Success after retry", usage_metadata=Mock(
                prompt_token_count=50, candidates_token_count=100, total_token_count=150
            ))
        ]
        mock_client.models.generate_content.side_effect = side_effects
        mock_genai.Client.return_value = mock_client

        # Mock types for configuration
        mock_config = Mock()
        mock_types.GenerateContentConfig.return_value = mock_config

        client = GeminiClient(api_config['gemini'])
        response = await client.generate_content("Test system prompt", "Test user message")

        assert response.success is True
        assert response.content == "Success after retry"
        assert mock_client.models.generate_content.call_count == 3

    def test_is_retryable_error(self, api_config, mock_environment_vars):
        """測試錯誤重試判斷"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.gemini_client.types'):
            client = GeminiClient(api_config['gemini'])

        # 可重試的錯誤
        assert client._is_retryable_error(Exception("Rate limit exceeded")) is True
        assert client._is_retryable_error(Exception("Server error 500")) is True
        assert client._is_retryable_error(Exception("Connection timeout")) is True

        # 不可重試的錯誤
        assert client._is_retryable_error(Exception("Invalid API key")) is False
        assert client._is_retryable_error(Exception("Authentication failed")) is False
        assert client._is_retryable_error(Exception("Bad request 400")) is False

    @patch('src.clients.gemini_client.genai')
    @patch('src.clients.gemini_client.types')
    def test_web_search_tool_creation(self, mock_types, mock_genai, api_config, mock_environment_vars):
        """測試網頁搜尋工具創建"""
        mock_client = Mock()
        mock_genai.Client.return_value = mock_client

        # Mock Google Search tool
        mock_google_search = Mock()
        mock_types.GoogleSearch.return_value = mock_google_search
        mock_tool = Mock()
        mock_types.Tool.return_value = mock_tool

        client = GeminiClient(api_config['gemini'])
        tools = client._build_tools()

        assert len(tools) == 1
        mock_types.GoogleSearch.assert_called_once()
        mock_types.Tool.assert_called_once_with(google_search=mock_google_search)

    @patch('src.clients.gemini_client.genai')
    @patch('src.clients.gemini_client.types')
    def test_web_search_disabled(self, mock_types, mock_genai, api_config, mock_environment_vars):
        """測試網頁搜尋功能關閉"""
        api_config['gemini']['web_search_enabled'] = False

        mock_client = Mock()
        mock_genai.Client.return_value = mock_client

        client = GeminiClient(api_config['gemini'])
        tools = client._build_tools()

        assert len(tools) == 0
        mock_types.GoogleSearch.assert_not_called()
        mock_types.Tool.assert_not_called()


class TestChatGPTClient:
    """ChatGPTClient 測試"""

    @patch('src.clients.chatgpt_client.AsyncOpenAI')
    def test_init_success(self, mock_openai, api_config, mock_environment_vars):
        """測試 ChatGPTClient 初始化成功"""
        client = ChatGPTClient(api_config['chatgpt'])

        assert client.model_name == 'gpt-5-mini'
        assert client.timeout == 120
        assert client.max_retries == 3
        assert client.web_search_enabled is True
        assert client.api_key == 'test_openai_key'

    def test_init_missing_api_key(self, api_config):
        """測試缺少 API key 的情況"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ConfigError) as exc_info:
                ChatGPTClient(api_config['chatgpt'])
            assert "OPENAI_API_KEY" in str(exc_info.value)

    @patch('src.clients.chatgpt_client.AsyncOpenAI', None)
    def test_init_missing_library(self, api_config, mock_environment_vars):
        """測試缺少 openai 函式庫"""
        with pytest.raises(ConfigError) as exc_info:
            ChatGPTClient(api_config['chatgpt'])
        assert "openai library not installed" in str(exc_info.value)

    @patch('src.clients.chatgpt_client.AsyncOpenAI')
    @pytest.mark.asyncio
    async def test_generate_content_success(self, mock_openai, api_config, mock_environment_vars):
        """測試成功生成內容"""
        # Mock ChatGPT API response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message = Mock()
        mock_response.choices[0].message.content = "Generated content from ChatGPT"
        mock_response.choices[0].message.tool_calls = None
        mock_response.usage = Mock()
        mock_response.usage.prompt_tokens = 80
        mock_response.usage.completion_tokens = 150
        mock_response.usage.total_tokens = 230

        mock_client = AsyncMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        client = ChatGPTClient(api_config['chatgpt'])
        response = await client.generate_content("Test prompt")

        assert response.success is True
        assert response.provider == "chatgpt"
        assert response.content == "Generated content from ChatGPT"
        assert response.token_usage.input_tokens == 80
        assert response.token_usage.output_tokens == 150
        assert response.token_usage.total_tokens == 230

    def test_get_tools_enabled(self, api_config, mock_environment_vars):
        """測試 Web Search tools 配置（啟用）"""
        with patch('src.clients.chatgpt_client.AsyncOpenAI'):
            client = ChatGPTClient(api_config['chatgpt'])
            tools = client._get_tools()

        assert len(tools) == 1
        assert tools[0]["type"] == "web_search"
        assert tools[0]["web_search"]["max_results"] == 5

    def test_get_tools_disabled(self, api_config, mock_environment_vars):
        """測試 Web Search tools 配置（停用）"""
        api_config['chatgpt']['web_search_enabled'] = False

        with patch('src.clients.chatgpt_client.AsyncOpenAI'):
            client = ChatGPTClient(api_config['chatgpt'])
            tools = client._get_tools()

        assert len(tools) == 0


class TestAPIManager:
    """APIManager 測試"""

    def test_init_success(self, temp_config_with_apis, mock_environment_vars):
        """測試 APIManager 初始化成功"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            enabled_providers = api_manager.get_enabled_providers()
            assert 'gemini' in enabled_providers
            assert 'chatgpt' in enabled_providers
            assert len(enabled_providers) == 2

    def test_init_no_providers_enabled(self, temp_config_with_apis):
        """測試沒有 API 提供者啟用的情況"""
        # 修改配置禁用所有 API
        with open(temp_config_with_apis, 'r') as f:
            config_data = yaml.safe_load(f)

        config_data['apis']['gemini']['enabled'] = False
        config_data['apis']['chatgpt']['enabled'] = False

        with open(temp_config_with_apis, 'w') as f:
            yaml.dump(config_data, f)

        # ConfigManager 應該在配置驗證階段就拒絕這個配置
        with pytest.raises(ConfigError) as exc_info:
            ConfigManager(temp_config_with_apis)
        assert "至少需要啟用一個 API 提供者" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_call_api_success(self, temp_config_with_apis, mock_environment_vars):
        """測試單一 API 調用成功"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            # Mock Gemini client response
            mock_response = APIResponse(
                provider="gemini",
                success=True,
                content="Test response",
                token_usage=TokenUsage(50, 100, 150),
                processing_time=1.0
            )

            with patch.object(api_manager.clients['gemini'], 'generate_content',
                            AsyncMock(return_value=mock_response)):

                result = await api_manager.call_api("gemini", "Test prompt")

                assert result.success is True
                assert result.provider == "gemini"
                assert result.content == "Test response"

    @pytest.mark.asyncio
    async def test_call_all_enabled_parallel(self, temp_config_with_apis, mock_environment_vars):
        """測試並行調用所有啟用的 API"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            # Mock responses
            gemini_response = APIResponse(
                provider="gemini", success=True, content="Gemini response",
                token_usage=TokenUsage(50, 100, 150), processing_time=1.0
            )
            chatgpt_response = APIResponse(
                provider="chatgpt", success=True, content="ChatGPT response",
                token_usage=TokenUsage(60, 120, 180), processing_time=1.5
            )

            with patch.object(api_manager.clients['gemini'], 'generate_content',
                            AsyncMock(return_value=gemini_response)), \
                 patch.object(api_manager.clients['chatgpt'], 'generate_content',
                            AsyncMock(return_value=chatgpt_response)):

                results = await api_manager.call_all_enabled("Test prompt")

                assert len(results) == 2
                providers = [r.provider for r in results]
                assert "gemini" in providers
                assert "chatgpt" in providers
                assert all(r.success for r in results)

    @pytest.mark.asyncio
    async def test_call_with_fallback(self, temp_config_with_apis, mock_environment_vars):
        """測試備援機制"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            # Mock Gemini 失敗，ChatGPT 成功
            gemini_response = APIResponse(
                provider="gemini", success=False, content="",
                token_usage=TokenUsage(0, 0, 0), error_message="API Error"
            )
            chatgpt_response = APIResponse(
                provider="chatgpt", success=True, content="ChatGPT fallback",
                token_usage=TokenUsage(60, 120, 180), processing_time=1.5
            )

            with patch.object(api_manager.clients['gemini'], 'generate_content',
                            AsyncMock(return_value=gemini_response)), \
                 patch.object(api_manager.clients['chatgpt'], 'generate_content',
                            AsyncMock(return_value=chatgpt_response)):

                result = await api_manager.call_with_fallback("Test prompt", preferred_provider="gemini")

                assert result.success is True
                assert result.provider == "chatgpt"
                assert result.content == "ChatGPT fallback"

    def test_get_provider_info(self, temp_config_with_apis, mock_environment_vars):
        """測試取得提供者資訊"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            # 測試 Gemini 資訊
            gemini_info = api_manager.get_provider_info("gemini")
            assert gemini_info is not None
            assert gemini_info["provider"] == "gemini"
            assert gemini_info["model"] == "gemini-2.5-flash"

            # 測試 ChatGPT 資訊
            chatgpt_info = api_manager.get_provider_info("chatgpt")
            assert chatgpt_info is not None
            assert chatgpt_info["provider"] == "chatgpt"
            assert chatgpt_info["web_search_enabled"] is True

    def test_get_summary(self, temp_config_with_apis, mock_environment_vars):
        """測試取得摘要資訊"""
        with patch('src.clients.gemini_client.genai'), \
             patch('src.clients.chatgpt_client.AsyncOpenAI'):

            config_manager = ConfigManager(temp_config_with_apis)
            api_manager = APIManager(config_manager)

            summary = api_manager.get_summary()

            assert "API Manager" in summary
            assert "2/2 providers enabled" in summary
            assert "gemini" in summary
            assert "chatgpt" in summary


if __name__ == '__main__':
    pytest.main([__file__, '-v'])