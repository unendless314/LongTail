"""
logging_utils 單元測試

測試日誌系統和 Token 追蹤功能：
- 日誌系統初始化
- Token 使用追蹤
- 統計資料生成
- 檔案輸出功能
"""

import os
import json
import logging
import tempfile
import time
from pathlib import Path
import pytest

from src.logging_utils import setup_logging, TokenTracker, get_logger, log_system_info
from src.data_models import LoggingConfig, TokenUsage


class TestSetupLogging:
    """日誌設定測試"""

    def test_setup_logging_console_only(self):
        """測試僅控制台輸出的日誌設定"""
        config = LoggingConfig(
            level='INFO',
            file_enabled=False,
            file_path='logs/test.log'
        )

        setup_logging(config)

        # 檢查根 logger 設定
        root_logger = logging.getLogger()
        assert root_logger.level == logging.INFO

        # 檢查 handlers (兼容 pytest capture)
        console_handlers = [h for h in root_logger.handlers if isinstance(h, logging.StreamHandler)]
        assert len(console_handlers) >= 1

    def test_setup_logging_with_file(self):
        """測試包含檔案輸出的日誌設定"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / 'test.log'

            config = LoggingConfig(
                level='DEBUG',
                file_enabled=True,
                file_path=str(log_file)
            )

            setup_logging(config)

            # 檢查根 logger 設定
            root_logger = logging.getLogger()
            assert root_logger.level == logging.DEBUG

            # 檢查檔案 handler
            file_handlers = [h for h in root_logger.handlers
                           if isinstance(h, logging.FileHandler)]
            assert len(file_handlers) >= 1

            # 檢查檔案 handler 級別（應該是 WARNING）
            file_handler = file_handlers[0]
            assert file_handler.level == logging.WARNING

    def test_setup_logging_creates_log_directory(self):
        """測試日誌設定會創建日誌目錄"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / 'subdir' / 'test.log'

            config = LoggingConfig(
                level='INFO',
                file_enabled=True,
                file_path=str(log_file)
            )

            setup_logging(config)

            # 檢查目錄是否被創建
            assert log_file.parent.exists()

    def test_get_logger(self):
        """測試取得 logger"""
        logger = get_logger('test_module')
        assert isinstance(logger, logging.Logger)
        assert logger.name == 'test_module'


class TestTokenTracker:
    """Token 追蹤器測試"""

    @pytest.fixture
    def tracker(self):
        """創建 TokenTracker 實例"""
        return TokenTracker()

    def test_initial_state(self, tracker):
        """測試初始狀態"""
        assert tracker.api_calls == 0
        assert tracker.token_usage == {"input": 0, "output": 0}
        assert tracker.provider_stats == {}
        assert tracker.call_history == []

    def test_log_api_call(self, tracker):
        """測試記錄 API 調用"""
        tracker.log_api_call(
            provider='gemini',
            input_tokens=100,
            output_tokens=200,
            processing_time=1.5,
            platform='Twitter'
        )

        # 檢查基本統計
        assert tracker.api_calls == 1
        assert tracker.token_usage["input"] == 100
        assert tracker.token_usage["output"] == 200

        # 檢查提供者統計
        assert 'gemini' in tracker.provider_stats
        gemini_stats = tracker.provider_stats['gemini']
        assert gemini_stats["calls"] == 1
        assert gemini_stats["input"] == 100
        assert gemini_stats["output"] == 200
        assert gemini_stats["processing_time"] == 1.5

        # 檢查調用歷史
        assert len(tracker.call_history) == 1
        call_record = tracker.call_history[0]
        assert call_record["provider"] == 'gemini'
        assert call_record["platform"] == 'Twitter'
        assert call_record["input_tokens"] == 100
        assert call_record["output_tokens"] == 200

    def test_log_multiple_api_calls(self, tracker):
        """測試記錄多次 API 調用"""
        # 第一次調用
        tracker.log_api_call('gemini', 100, 200, 1.0)
        # 第二次調用（不同提供者）
        tracker.log_api_call('chatgpt', 150, 250, 2.0)
        # 第三次調用（相同提供者）
        tracker.log_api_call('gemini', 50, 100, 0.5)

        # 檢查總計
        assert tracker.api_calls == 3
        assert tracker.token_usage["input"] == 300  # 100 + 150 + 50
        assert tracker.token_usage["output"] == 550  # 200 + 250 + 100

        # 檢查提供者統計
        assert len(tracker.provider_stats) == 2

        gemini_stats = tracker.provider_stats['gemini']
        assert gemini_stats["calls"] == 2
        assert gemini_stats["input"] == 150  # 100 + 50
        assert gemini_stats["output"] == 300  # 200 + 100

        chatgpt_stats = tracker.provider_stats['chatgpt']
        assert chatgpt_stats["calls"] == 1
        assert chatgpt_stats["input"] == 150
        assert chatgpt_stats["output"] == 250

    def test_log_token_usage_object(self, tracker):
        """測試使用 TokenUsage 物件記錄調用"""
        token_usage = TokenUsage(input_tokens=300, output_tokens=500, total_tokens=800)

        tracker.log_token_usage(
            token_usage=token_usage,
            provider='gemini',
            processing_time=2.0,
            platform='LinkedIn'
        )

        assert tracker.api_calls == 1
        assert tracker.token_usage["input"] == 300
        assert tracker.token_usage["output"] == 500

        call_record = tracker.call_history[0]
        assert call_record["platform"] == 'LinkedIn'

    def test_get_summary(self, tracker):
        """測試取得使用統計摘要"""
        tracker.log_api_call('gemini', 100, 200, 1.0)
        tracker.log_api_call('chatgpt', 150, 250, 1.5)

        summary = tracker.get_summary()

        assert 'Token 使用統計' in summary
        assert '總調用: 2' in summary
        assert '總 Token: 700' in summary  # 100+200+150+250
        assert '輸入: 250' in summary  # 100+150
        assert '輸出: 450' in summary  # 200+250

    def test_get_provider_summary(self, tracker):
        """測試取得提供者統計摘要"""
        tracker.log_api_call('gemini', 100, 200, 1.0)
        tracker.log_api_call('gemini', 50, 100, 2.0)

        summary = tracker.get_provider_summary('gemini')

        assert 'gemini 統計' in summary
        assert '調用: 2' in summary
        assert 'Token: 450' in summary  # 100+200+50+100
        assert '輸入: 150' in summary  # 100+50
        assert '輸出: 300' in summary  # 200+100
        assert '平均處理時間: 1.50s' in summary  # (1.0+2.0)/2

    def test_get_provider_summary_no_data(self, tracker):
        """測試取得無資料提供者的統計摘要"""
        summary = tracker.get_provider_summary('nonexistent')
        assert '提供者 nonexistent 無調用記錄' in summary

    def test_get_detailed_stats(self, tracker):
        """測試取得詳細統計資料"""
        tracker.log_api_call('gemini', 100, 200, 1.0)
        time.sleep(0.1)  # 確保有一些經過時間

        stats = tracker.get_detailed_stats()

        assert stats["total_calls"] == 1
        assert stats["total_tokens"]["input"] == 100
        assert stats["total_tokens"]["output"] == 200
        assert stats["total_tokens"]["total"] == 300

        assert 'gemini' in stats["provider_stats"]
        assert stats["elapsed_time"] > 0
        assert stats["calls_per_minute"] > 0
        assert stats["tokens_per_minute"] > 0

    def test_reset(self, tracker):
        """測試重置統計資料"""
        tracker.log_api_call('gemini', 100, 200, 1.0)

        # 確認有資料
        assert tracker.api_calls == 1
        assert len(tracker.provider_stats) == 1

        # 重置
        tracker.reset()

        # 確認已重置
        assert tracker.api_calls == 0
        assert tracker.token_usage == {"input": 0, "output": 0}
        assert tracker.provider_stats == {}
        assert tracker.call_history == []

    def test_export_history(self, tracker):
        """測試匯出調用歷史"""
        with tempfile.TemporaryDirectory() as temp_dir:
            export_file = Path(temp_dir) / 'history.json'

            # 記錄一些調用
            tracker.log_api_call('gemini', 100, 200, 1.0, 'Twitter')
            tracker.log_api_call('chatgpt', 150, 250, 1.5, 'LinkedIn')

            # 匯出歷史
            tracker.export_history(str(export_file))

            # 檢查檔案是否存在
            assert export_file.exists()

            # 檢查檔案內容
            with open(export_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert 'summary' in data
            assert 'call_history' in data

            # 檢查摘要資料
            summary = data['summary']
            assert summary['total_calls'] == 2
            assert summary['total_tokens']['total'] == 700

            # 檢查調用歷史
            history = data['call_history']
            assert len(history) == 2
            assert history[0]['provider'] == 'gemini'
            assert history[0]['platform'] == 'Twitter'
            assert history[1]['provider'] == 'chatgpt'
            assert history[1]['platform'] == 'LinkedIn'


class TestLogSystemInfo:
    """系統資訊日誌測試"""

    def test_log_system_info(self, caplog):
        """測試記錄系統啟動資訊"""
        with caplog.at_level(logging.INFO):
            log_system_info(
                config_file='config/test.yaml',
                input_folder='data/input',
                enabled_apis=['gemini', 'chatgpt'],
                enabled_platforms=['Twitter', 'LinkedIn'],
                file_count=5
            )

        # 檢查日誌記錄
        log_messages = [record.message for record in caplog.records]

        assert any('Phase 18 系統啟動' in msg for msg in log_messages)
        assert any('config/test.yaml' in msg for msg in log_messages)
        assert any('data/input' in msg for msg in log_messages)
        assert any('gemini, chatgpt' in msg for msg in log_messages)
        assert any('Twitter, LinkedIn' in msg for msg in log_messages)
        assert any('5 個' in msg for msg in log_messages)


class TestIntegration:
    """整合測試"""

    def test_logging_and_tracking_integration(self):
        """測試日誌系統和追蹤器的整合使用"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / 'integration_test.log'

            # 設定日誌系統
            config = LoggingConfig(
                level='INFO',
                file_enabled=True,
                file_path=str(log_file)
            )
            setup_logging(config)

            # 創建追蹤器並記錄調用
            tracker = TokenTracker()
            tracker.log_api_call('gemini', 100, 200, 1.0, 'Twitter')

            # 檢查追蹤器狀態
            assert tracker.api_calls == 1

            # 檢查日誌檔案是否被創建（雖然可能沒有內容，因為 INFO 級別不會寫入檔案）
            logger = get_logger(__name__)
            logger.warning("Integration test warning message")

            # 如果檔案啟用，應該有 WARNING 級別的訊息
            if log_file.exists():
                content = log_file.read_text()
                assert 'Integration test warning message' in content


if __name__ == '__main__':
    pytest.main([__file__, '-v'])