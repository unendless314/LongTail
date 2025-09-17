# tests/test_data_types.py - 數據結構測試

import pytest
from src.data_types import (
    ArticleData, ProcessingError, ProcessingStats, TokenStats,
    APIResponse, APIResult, ProcessingStatus
)


class TestProcessingStats:
    """處理統計測試類"""

    def test_initial_stats(self):
        """測試初始統計狀態"""
        stats = ProcessingStats()

        assert stats.total_files == 0
        assert stats.success_count == 0
        assert stats.failed_count == 0
        assert stats.skipped_count == 0
        assert stats.success_rate == 0.0
        assert len(stats.errors) == 0

    def test_add_success(self):
        """測試添加成功記錄"""
        stats = ProcessingStats()
        stats.add_success()

        assert stats.total_files == 1
        assert stats.success_count == 1
        assert stats.success_rate == 100.0

    def test_add_error(self):
        """測試添加錯誤記錄"""
        stats = ProcessingStats()
        error = ProcessingError(
            filename="test.md",
            error_type="yaml_missing",
            error_message="No YAML front matter found"
        )
        stats.add_error(error)

        assert stats.total_files == 1
        assert stats.failed_count == 1
        assert len(stats.errors) == 1
        assert stats.success_rate == 0.0

    def test_mixed_results(self):
        """測試混合結果統計"""
        stats = ProcessingStats()
        stats.add_success()
        stats.add_success()
        stats.add_skip()

        error = ProcessingError(
            filename="error.md",
            error_type="parse_error",
            error_message="Parse failed"
        )
        stats.add_error(error)

        assert stats.total_files == 4
        assert stats.success_count == 2
        assert stats.failed_count == 1
        assert stats.skipped_count == 1
        assert stats.success_rate == 50.0


class TestTokenStats:
    """Token 統計測試類"""

    def test_initial_token_stats(self):
        """測試初始 token 統計"""
        stats = TokenStats()

        assert stats.prompt_tokens == 0
        assert stats.completion_tokens == 0
        assert stats.total_tokens == 0

    def test_add_usage(self):
        """測試累積 token 使用量"""
        stats = TokenStats()
        stats.add_usage(100, 50)

        assert stats.prompt_tokens == 100
        assert stats.completion_tokens == 50
        assert stats.total_tokens == 150

    def test_multiple_usage(self):
        """測試多次累積"""
        stats = TokenStats()
        stats.add_usage(100, 50)
        stats.add_usage(200, 75)

        assert stats.prompt_tokens == 300
        assert stats.completion_tokens == 125
        assert stats.total_tokens == 425


class TestArticleData:
    """文章數據測試類"""

    def test_article_data_creation(self):
        """測試文章數據創建"""
        article = ArticleData(
            id=1297,
            title="Test Article",
            summary="Test summary",
            keywords=["test", "article"],
            metadata={"author": "test_author"},
            headings=["H1: Test", "H2: Section"],
            filename="1297_test.md"
        )

        assert article.id == 1297
        assert article.title == "Test Article"
        assert article.status == ProcessingStatus.SUCCESS
        assert len(article.keywords) == 2
        assert "author" in article.metadata


if __name__ == "__main__":
    pytest.main([__file__])