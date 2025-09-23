"""
Phase 18 整合測試

端到端測試，驗證完整系統功能：
- 配置管理
- 平台路由處理
- API 管理
- 輸出管理
- 完整工作流程
"""

import os
import pytest
import tempfile
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

# 添加 src 目錄到 Python 路徑
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from src.config_manager import ConfigManager
from src.platform_router import PlatformRouter
from src.output_manager import OutputManager
from src.data_models import APIResponse, TokenUsage, ArticleInput
from src.exceptions import ConfigError, PlatformError


# 測試資料夾和配置
@pytest.fixture
def temp_test_dir():
    """創建臨時測試目錄"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def test_config_file(temp_test_dir):
    """創建測試配置檔案"""
    config_dir = temp_test_dir / "config"
    config_dir.mkdir()

    prompts_dir = temp_test_dir / "prompts"
    prompts_dir.mkdir()

    # 創建測試 prompt 檔案
    twitter_prompt = prompts_dir / "twitter_master.txt"
    twitter_prompt.write_text("Twitter prompt: {article_content}", encoding='utf-8')

    linkedin_prompt = prompts_dir / "linkedin_master.txt"
    linkedin_prompt.write_text("LinkedIn prompt: {article_content}", encoding='utf-8')

    # 創建測試配置
    config_content = f"""
apis:
  gemini:
    enabled: true
    model: "gemini-2.5-flash"
    timeout: 60
    max_retries: 2
    web_search_enabled: true
  chatgpt:
    enabled: false
    model: "gpt-5-mini"
    timeout: 60
    max_retries: 2
    web_search_enabled: true

platforms:
  Twitter:
    system_prompt_file: "{twitter_prompt}"
    enabled: true
  LinkedIn:
    system_prompt_file: "{linkedin_prompt}"
    enabled: false

input:
  folder_path: "{temp_test_dir / 'input'}"

output:
  base_path: "{temp_test_dir / 'output'}"
  file_format: "{{article_id}}_{{platform}}.md"

logging:
  level: "INFO"
  file_enabled: true
  file_path: "{temp_test_dir / 'logs' / 'test.log'}"
"""

    config_file = config_dir / "test.yaml"
    config_file.write_text(config_content, encoding='utf-8')

    return str(config_file)


@pytest.fixture
def test_article():
    """創建測試文章"""
    return ArticleInput(
        id="test_2024",
        title="Test Article",
        content="""# 測試文章

這是一篇測試用的加密貨幣文章，用於驗證系統的完整功能。

## 主要內容
- 比特幣價格分析
- 市場趨勢預測
- 投資建議

文章內容足夠長度以通過內容驗證。""",
        file_path="/test/path/article.md"
    )


@pytest.fixture
def mock_api_response():
    """模擬 API 回應"""
    return APIResponse.success_response(
        provider="gemini",
        content="這是生成的社群內容",
        token_usage=TokenUsage(100, 50, 150),
        processing_time=1.5
    )


class TestConfigManagerIntegration:
    """配置管理器整合測試"""

    def test_config_loading_and_validation(self, test_config_file):
        """測試配置載入和驗證"""
        config_manager = ConfigManager(test_config_file)

        # 驗證配置正確載入
        assert config_manager.config_path == test_config_file
        assert len(config_manager.get_enabled_apis()) == 1
        assert 'gemini' in config_manager.get_enabled_apis()
        assert len(config_manager.get_enabled_platforms()) == 1
        assert 'Twitter' in config_manager.get_enabled_platforms()

    def test_api_key_simulation(self, test_config_file):
        """測試 API Key 獲取（使用環境變數模擬）"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key_123'}):
            config_manager = ConfigManager(test_config_file)
            api_key = config_manager.get_api_key('gemini')
            assert api_key == 'test_key_123'


class TestPlatformRouterIntegration:
    """平台路由器整合測試"""

    @pytest.mark.asyncio
    async def test_router_initialization(self, test_config_file):
        """測試路由器初始化"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient'):
                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)

                # 驗證初始化成功
                assert len(router.platform_masters) == 1
                assert 'Twitter' in router.platform_masters

    @pytest.mark.asyncio
    async def test_article_processing_mock(self, test_config_file, test_article, mock_api_response):
        """測試文章處理（使用模擬 API）"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient') as mock_client_class:
                # 設定模擬 API 客戶端
                mock_client = Mock()
                mock_client.generate_content = AsyncMock(return_value=mock_api_response)
                mock_client.get_client_info.return_value = {
                    'model': 'gemini-2.5-flash',
                    'timeout': 60
                }
                mock_client_class.return_value = mock_client

                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)

                # 執行文章處理
                results = await router.process_article(test_article.content, test_article.id)

                # 驗證結果
                assert len(results) == 1
                result = results[0]
                assert result.article_id == test_article.id
                assert result.platform == 'Twitter'
                assert result.provider == 'gemini'
                assert result.content == mock_api_response.content
                assert result.token_usage.total_tokens == 150

    @pytest.mark.asyncio
    async def test_content_validation(self, test_config_file):
        """測試內容驗證"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient'):
                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)

                # 測試空內容
                with pytest.raises(PlatformError):
                    await router.process_article("", "test_id")

                # 測試過短內容
                with pytest.raises(PlatformError):
                    await router.process_article("短", "test_id")


class TestOutputManagerIntegration:
    """輸出管理器整合測試"""

    def test_output_manager_initialization(self, test_config_file, temp_test_dir):
        """測試輸出管理器初始化"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            config_manager = ConfigManager(test_config_file)
            output_manager = OutputManager(config_manager)

            # 驗證目錄創建
            assert output_manager.base_path.exists()
            assert (output_manager.base_path / "gemini").exists()

    def test_result_saving(self, test_config_file, temp_test_dir):
        """測試結果保存"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            from src.data_models import ProcessResult
            from datetime import datetime

            config_manager = ConfigManager(test_config_file)
            output_manager = OutputManager(config_manager)

            # 創建測試結果
            result = ProcessResult(
                article_id="test_2024",
                platform="Twitter",
                provider="gemini",
                content="測試生成內容",
                token_usage=TokenUsage(100, 50, 150),
                file_path="",
                timestamp=datetime.now(),
                processing_time=1.5
            )

            # 保存結果
            saved_path = output_manager.save_result(result)

            # 驗證檔案創建
            assert Path(saved_path).exists()
            assert "test_2024_Twitter.md" in saved_path

            # 驗證檔案內容
            with open(saved_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "測試生成內容" in content
                assert "gemini" in content
                assert "150" in content  # token 統計


class TestEndToEndIntegration:
    """端到端整合測試"""

    @pytest.mark.asyncio
    async def test_complete_workflow(self, test_config_file, temp_test_dir, test_article, mock_api_response):
        """測試完整工作流程"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient') as mock_client_class:
                # 設定模擬 API 客戶端
                mock_client = Mock()
                mock_client.generate_content = AsyncMock(return_value=mock_api_response)
                mock_client.get_client_info.return_value = {
                    'model': 'gemini-2.5-flash',
                    'timeout': 60
                }
                mock_client_class.return_value = mock_client

                # 初始化系統組件
                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)
                output_manager = OutputManager(config_manager)

                # 執行完整流程
                results = await router.process_article(test_article.content, test_article.id)

                # 保存結果
                saved_paths = []
                for result in results:
                    path = output_manager.save_result(result)
                    saved_paths.append(path)

                # 驗證完整流程
                assert len(results) == 1
                assert len(saved_paths) == 1
                assert Path(saved_paths[0]).exists()

                # 驗證輸出內容
                with open(saved_paths[0], 'r', encoding='utf-8') as f:
                    content = f.read()
                    assert mock_api_response.content in content

    @pytest.mark.asyncio
    async def test_batch_processing(self, test_config_file, temp_test_dir, mock_api_response):
        """測試批量處理"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient') as mock_client_class:
                # 設定模擬 API 客戶端
                mock_client = Mock()
                mock_client.generate_content = AsyncMock(return_value=mock_api_response)
                mock_client.get_client_info.return_value = {
                    'model': 'gemini-2.5-flash',
                    'timeout': 60
                }
                mock_client_class.return_value = mock_client

                # 準備多篇文章
                articles = [
                    ArticleInput(f"test_{i}", f"Test Article {i}",
                               f"This is test article {i} with sufficient content for validation.",
                               f"/test/path/article_{i}.md")
                    for i in range(3)
                ]

                # 初始化系統組件
                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)
                output_manager = OutputManager(config_manager)

                # 執行批量處理
                batch_results = await router.process_batch(articles)

                # 保存批量結果
                saved_paths = output_manager.save_batch_results(batch_results)

                # 驗證批量處理
                assert len(batch_results) == 3
                assert len(saved_paths) == 3

                # 驗證每個結果
                for article_id, results in batch_results.items():
                    assert len(results) == 1  # 一個平台一個結果
                    assert article_id in saved_paths
                    assert len(saved_paths[article_id]) == 1

    def test_error_handling(self, test_config_file):
        """測試錯誤處理"""
        # 測試無效配置
        with pytest.raises(ConfigError):
            ConfigManager("/nonexistent/config.yaml")

        # 測試缺少 API Key
        with pytest.raises(ConfigError):
            config_manager = ConfigManager(test_config_file)
            config_manager.get_api_key('gemini')  # 無環境變數


class TestSystemResiliency:
    """系統韌性測試"""

    @pytest.mark.asyncio
    async def test_api_failure_handling(self, test_config_file, test_article):
        """測試 API 失敗處理"""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            with patch('src.clients.gemini_client.GeminiClient') as mock_client_class:
                # 設定 API 失敗模擬
                mock_client = Mock()
                mock_client.generate_content = AsyncMock(side_effect=Exception("API Error"))
                mock_client.get_client_info.return_value = {
                    'model': 'gemini-2.5-flash',
                    'timeout': 60
                }
                mock_client_class.return_value = mock_client

                config_manager = ConfigManager(test_config_file)
                router = PlatformRouter(config_manager)

                # API 失敗應該被妥善處理
                results = await router.process_article(test_article.content, test_article.id)

                # 應該返回空結果而不是拋出異常
                assert len(results) == 0

    def test_disk_space_handling(self, test_config_file, temp_test_dir):
        """測試磁碟空間不足處理"""
        # 這個測試在實際環境中較難模擬，但可以測試路徑創建邏輯
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            config_manager = ConfigManager(test_config_file)

            # 測試無效輸出路徑
            config_manager.config['output']['base_path'] = "/root/forbidden_path"

            # 應該優雅處理權限錯誤
            try:
                output_manager = OutputManager(config_manager)
            except Exception as e:
                # 預期的權限錯誤
                assert "Permission" in str(e) or "forbidden" in str(e)


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])