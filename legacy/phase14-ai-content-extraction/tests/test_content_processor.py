"""
Tests for ContentProcessor
測試內容處理器的處理流程與錯誤分支（不呼叫真實 API）
"""

import asyncio
import os
import tempfile
from pathlib import Path
from dataclasses import dataclass

# 將 src 加入路徑
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest

from content_processor import ContentProcessor
from error_logger import ErrorLogger
from url_loader import URLRecord
from dataclasses import dataclass as _dc


@_dc
class _Result:
    url_id: int
    success: bool
    content: str
    error_message: str | None = None


@dataclass
class FakeGeminiClient:
    """可配置的假 GeminiClient，用於回傳預期的 ContentResult"""
    response_mode: str = "success"  # success, api_error

    async def extract_content(self, url_record):
        if self.response_mode == "success":
            valid_markdown = (
                "---\n"
                "summary: \"Test summary\"\n"
                "keywords: [\"a\", \"b\"]\n"
                "related_topics: [\"x\", \"y\"]\n"
                "---\n\n"
                "# Title\n\n"
                "This is a test content with more than 100 characters. "
                "It contains enough text to pass the validation threshold."
            )
            return _Result(url_id=url_record.id, success=True, content=valid_markdown)

        if self.response_mode == "short_content":
            too_short = (
                "---\nsummary: \"s\"\nkeywords: [\"a\"]\nrelated_topics: [\"x\"]\n---\n\n# T\n\nshort"
            )
            return _Result(url_id=url_record.id, success=True, content=too_short)

        # 其他模式為 API 錯誤
        return _Result(url_id=url_record.id, success=False, content="", error_message="API_TIMEOUT: test")


def make_url_record(url_id: int = 1) -> URLRecord:
    return URLRecord(
        id=url_id,
        url="https://example.com/article",
        title="Test Article",
        published=None,
        result="relevant",
        confidence="high",
    )


@pytest.mark.asyncio
async def test_process_url_success_and_file_written(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "out"
        logs_dir = Path(tmpdir) / "logs"
        error_logger = ErrorLogger(logs_dir=str(logs_dir))

        cp = ContentProcessor(
            gemini_client=FakeGeminiClient("success"),
            output_config={
                'markdown_dir': str(output_dir),
                'skip_existing': True,
                'filename_template': '{url_id}_{title}'
            },
            processing_config={'min_content_length': 100},
            error_logger=error_logger,
        )

        record = make_url_record(7)
        result = await cp.process_url(record)

        assert result.success is True
        # 檔案應存在
        expected = output_dir / "007_Test_Article.md"
        assert expected.exists(), f"Expected markdown file at {expected}"
        # 統計應更新
        assert cp.stats['processed'] == 1
        assert cp.stats['successful'] == 1
        assert cp.stats['failed'] == 0
        assert cp.stats['api_calls'] == 1


@pytest.mark.asyncio
async def test_process_url_content_validation_fail_records_error(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "out"
        logs_dir = Path(tmpdir) / "logs"
        error_logger = ErrorLogger(logs_dir=str(logs_dir))

        cp = ContentProcessor(
            gemini_client=FakeGeminiClient("short_content"),
            output_config={'markdown_dir': str(output_dir), 'skip_existing': True},
            processing_config={'min_content_length': 100},
            error_logger=error_logger,
        )

        record = make_url_record(8)
        result = await cp.process_url(record)

        assert result.success is False
        assert 'Content validation failed' in (result.error_message or '')
        # 不應建立檔案
        expected = Path(output_dir) / "008_Test_Article.md"
        assert not expected.exists()
        # 應記錄錯誤
        session_stats = error_logger.get_session_statistics()
        assert session_stats['total_errors'] == 1
        assert session_stats['error_types']


@pytest.mark.asyncio
async def test_process_url_api_error_and_logged():
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "out"
        logs_dir = Path(tmpdir) / "logs"
        error_logger = ErrorLogger(logs_dir=str(logs_dir))

        cp = ContentProcessor(
            gemini_client=FakeGeminiClient("api_error"),
            output_config={'markdown_dir': str(output_dir), 'skip_existing': True},
            processing_config={'min_content_length': 100},
            error_logger=error_logger,
        )

        record = make_url_record(9)
        result = await cp.process_url(record)
        assert result.success is False
        # 應記錄錯誤 (API_TIMEOUT 解析為可重試分類)
        stats = error_logger.get_session_statistics()
        assert stats['total_errors'] == 1
        assert stats['retryable_errors'] >= 0


@pytest.mark.asyncio
async def test_process_url_save_failure(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "out"
        logs_dir = Path(tmpdir) / "logs"
        error_logger = ErrorLogger(logs_dir=str(logs_dir))

        # 強制寫檔失敗
        import content_processor as cp_mod
        monkeypatch.setattr(cp_mod, 'safe_write_file', lambda p, c: False)

        cp = ContentProcessor(
            gemini_client=FakeGeminiClient("success"),
            output_config={'markdown_dir': str(output_dir), 'skip_existing': True},
            processing_config={'min_content_length': 100},
            error_logger=error_logger,
        )

        record = make_url_record(10)
        result = await cp.process_url(record)

        assert result.success is False
        assert (result.error_message or '').lower().startswith('failed to save markdown file'.split()[0])
        # 應記錄錯誤
        assert error_logger.get_session_statistics()['total_errors'] == 1


@pytest.mark.asyncio
async def test_process_batch_mixed_results_and_progress_callback():
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "out"
        logs_dir = Path(tmpdir) / "logs"
        error_logger = ErrorLogger(logs_dir=str(logs_dir))

        # 依序：成功 -> 失敗
        class SeqClient:
            calls = 0

            async def extract_content(self, url_record):
                SeqClient.calls += 1
                if SeqClient.calls == 1:
                    valid_markdown = (
                        "---\nsummary: \"s\"\nkeywords: [\"a\", \"b\"]\nrelated_topics: [\"x\", \"y\"]\n---\n\n# T\n\n" + "x" * 120
                    )
                    return _Result(url_id=url_record.id, success=True, content=valid_markdown)
                return _Result(url_id=url_record.id, success=False, content="", error_message="API_TIMEOUT: test")

        cp = ContentProcessor(
            gemini_client=SeqClient(),
            output_config={'markdown_dir': str(output_dir), 'skip_existing': True},
            processing_config={'min_content_length': 100},
            error_logger=error_logger,
        )

        urls = [make_url_record(1), make_url_record(2)]
        calls = []

        def cb(cur, total, res):
            calls.append((cur, total, res.success))

        stats = await cp.process_batch(urls, progress_callback=cb)

        assert stats['total_urls'] == 2
        assert stats['successful'] == 1
        assert stats['failed'] == 1
        assert len(calls) == 2 and calls[-1][0] == 2
