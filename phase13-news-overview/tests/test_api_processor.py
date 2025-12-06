# tests/test_api_processor.py - API 處理器測試

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.api_processor import APIProcessor
from src.data_types import SystemConfig, OverviewData, ProcessingStats, TokenStats


class TestAPIProcessor:
    """API 處理器測試類"""

    @pytest.fixture
    def sample_config(self):
        """創建測試用配置"""
        return SystemConfig(
            llm_model="gpt-4o-mini",
            llm_temperature=0.7,
            llm_max_tokens=1000,
            llm_timeout=180,
            extract_only=False,
            generate_csv=False,
            required_fields=["summary", "keywords"],
            input_dir="test_input",
            output_dir="test_output",
            prompt_template="config/prompts/evaluation.txt",
            report_filename="test_report.md",
            overview_filename="test_overview.json"
        )

    @pytest.fixture
    def sample_overview(self):
        """創建測試用總覽數據"""
        articles = [
            {
                "id": 1297,
                "title": "Test Article",
                "summary": "Test summary",
                "keywords": ["test", "article"],
                "metadata": {"author": "test"},
                "headings": ["H1: Test"]
            }
        ]

        stats = ProcessingStats()
        stats.add_success()

        return OverviewData(
            articles=articles,
            generated_at="2024-12-16T10:00:00",
            total_count=1,
            processing_stats=stats
        )

    @patch('src.api_processor.get_api_credentials')
    def test_init_success(self, mock_get_credentials, sample_config):
        """測試成功初始化"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        with patch('src.api_processor.OpenAI') as mock_openai:
            mock_client = Mock()
            mock_openai.return_value = mock_client

            processor = APIProcessor(sample_config)

            assert processor.config == sample_config
            assert processor.system_prompt is not None  # 應該載入了 prompt
            mock_openai.assert_called_once_with(api_key="fake-api-key")

    def test_build_user_message(self, sample_config, sample_overview):
        """測試構建用戶消息"""
        with patch('src.api_processor.get_api_credentials') as mock_get_credentials:
            mock_get_credentials.return_value = ("fake-api-key", None, None)

            with patch('src.api_processor.OpenAI'):
                processor = APIProcessor(sample_config)

                message = processor.build_user_message(sample_overview.articles)

                # 檢查是否為有效 JSON
                data = json.loads(message)
                assert "articles" in data
                assert len(data["articles"]) == 1
                assert data["articles"][0]["id"] == 1297

    @patch('src.api_processor.get_api_credentials')
    def test_should_retry(self, mock_get_credentials, sample_config):
        """測試重試判斷邏輯"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        with patch('src.api_processor.OpenAI'):
            processor = APIProcessor(sample_config)

            # 應該重試的錯誤
            assert processor._should_retry(Exception("timeout error"))
            assert processor._should_retry(Exception("connection failed"))
            assert processor._should_retry(Exception("rate_limit exceeded"))
            assert processor._should_retry(Exception("429 too many requests"))

            # 不應該重試的錯誤
            assert not processor._should_retry(Exception("invalid api key"))
            assert not processor._should_retry(Exception("400 bad request"))

    @patch('src.api_processor.get_api_credentials')
    def test_call_api_success(self, mock_get_credentials, sample_config):
        """測試成功的 API 調用"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        # 模擬成功的 API 回應
        mock_response = Mock()
        mock_choice = Mock()
        mock_message = Mock()
        mock_message.content = "Test response content"
        mock_choice.message = mock_message
        mock_response.choices = [mock_choice]
        mock_usage = Mock()
        mock_usage.prompt_tokens = 100
        mock_usage.completion_tokens = 50
        mock_response.usage = mock_usage

        with patch('src.api_processor.OpenAI') as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = mock_response
            mock_openai.return_value = mock_client

            processor = APIProcessor(sample_config)
            response = processor.call_api("system message", "user message")

            assert response.success is True
            assert response.content == "Test response content"
            assert response.token_usage.prompt_tokens == 100
            assert response.token_usage.completion_tokens == 50
            assert response.retry_count == 0

    @patch('src.api_processor.get_api_credentials')
    def test_call_api_with_retry(self, mock_get_credentials, sample_config):
        """測試帶重試的 API 調用"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        with patch('src.api_processor.OpenAI') as mock_openai:
            mock_client = Mock()

            # 前兩次調用失敗，第三次成功
            mock_client.chat.completions.create.side_effect = [
                Exception("timeout"),  # 第一次失敗
                Exception("connection error"),  # 第二次失敗
                self._create_success_response()  # 第三次成功
            ]

            mock_openai.return_value = mock_client

            with patch('time.sleep'):  # 跳過睡眠等待
                processor = APIProcessor(sample_config)
                response = processor.call_api("system message", "user message", max_retries=3)

                assert response.success is True
                assert response.retry_count == 2  # 重試了 2 次
                assert mock_client.chat.completions.create.call_count == 3

    def _create_success_response(self):
        """創建成功的模擬回應"""
        mock_response = Mock()
        mock_choice = Mock()
        mock_message = Mock()
        mock_message.content = "Success response"
        mock_choice.message = mock_message
        mock_response.choices = [mock_choice]

        mock_usage = Mock()
        mock_usage.prompt_tokens = 100
        mock_usage.completion_tokens = 50
        mock_response.usage = mock_usage
        return mock_response

    @patch('src.api_processor.get_api_credentials')
    def test_save_report(self, mock_get_credentials, sample_config):
        """測試保存報告"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        with patch('src.api_processor.OpenAI'):
            processor = APIProcessor(sample_config)

            with tempfile.TemporaryDirectory() as temp_dir:
                report_content = "# Test Report\n\nThis is a test report."
                report_path = processor.save_report(report_content, temp_dir)

                # 檢查文件是否存在
                assert report_path.exists()

                # 檢查文件內容
                content = report_path.read_text(encoding='utf-8')
                assert content == report_content

                # 檢查檔名格式（應該包含日期）
                assert "test_report.md" in report_path.name
                assert len(report_path.name) > len("test_report.md")  # 應該有時間戳前綴

    @patch('src.api_processor.get_api_credentials')
    def test_process_and_save_success(self, mock_get_credentials, sample_config, sample_overview):
        """測試完整處理流程成功案例"""
        mock_get_credentials.return_value = ("fake-api-key", None, None)

        with patch('src.api_processor.OpenAI') as mock_openai:
            mock_client = Mock()
            mock_client.chat.completions.create.return_value = self._create_success_response()
            mock_openai.return_value = mock_client

            processor = APIProcessor(sample_config)

            with tempfile.TemporaryDirectory() as temp_dir:
                result = processor.process_and_save(sample_overview, temp_dir)

                assert result["success"] is True
                assert result["report_path"] is not None
                assert result["report_path"].exists()
                assert result["token_stats"].total_tokens == 150
                assert result["error_message"] is None


if __name__ == "__main__":
    pytest.main([__file__])