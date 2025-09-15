"""
Tests for URLRecord and URLLoader
测试 URL 记录数据结构和加载器功能
"""

import pytest
from datetime import datetime
from pathlib import Path

# 添加 src 目录到 Python 路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from url_loader import URLRecord, URLLoader


class TestURLRecord:
    """URLRecord 数据结构测试类"""

    def test_urlrecord_creation(self):
        """测试 URLRecord 创建"""
        record = URLRecord(
            id=1,
            url="https://example.com/article",
            title="Test Article",
            published=datetime(2023, 1, 15),
            result="relevant",
            confidence="high"
        )

        assert record.id == 1
        assert record.url == "https://example.com/article"
        assert record.title == "Test Article"
        assert record.published == datetime(2023, 1, 15)
        assert record.result == "relevant"
        assert record.confidence == "high"

    def test_urlrecord_str_representation(self):
        """测试 URLRecord 字符串表示"""
        record = URLRecord(
            id=123,
            url="https://test.com",
            title="Test",
            published=datetime(2023, 5, 20),
            result="uncertain",
            confidence="medium"
        )

        str_repr = str(record)
        assert "URLRecord(id=123" in str_repr
        assert "result=uncertain" in str_repr
        assert "confidence=medium" in str_repr
        assert "2023-05-20" in str_repr

    def test_urlrecord_str_no_published_date(self):
        """测试没有发布日期的 URLRecord 字符串表示"""
        record = URLRecord(
            id=456,
            url="https://test.com",
            title="Test",
            published=None,
            result="relevant",
            confidence="low"
        )

        str_repr = str(record)
        assert "Unknown" in str_repr

    def test_valid_url_check(self):
        """测试 URL 有效性检查"""
        # 有效 URL
        valid_record = URLRecord(
            id=1, url="https://example.com/article", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert valid_record.is_valid_url() is True

        # 有效 HTTP URL
        http_record = URLRecord(
            id=2, url="http://example.com/page", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert http_record.is_valid_url() is True

        # 无效 URL - 空字符串
        empty_record = URLRecord(
            id=3, url="", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert empty_record.is_valid_url() is False

        # 无效 URL - None
        none_record = URLRecord(
            id=4, url=None, title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert none_record.is_valid_url() is False

        # 无效 URL - 不是 http/https
        invalid_record = URLRecord(
            id=5, url="ftp://example.com", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert invalid_record.is_valid_url() is False

        # 无效 URL - 太短
        short_record = URLRecord(
            id=6, url="http://a", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert short_record.is_valid_url() is False

    def test_file_extension_detection(self):
        """测试文件扩展名检测"""
        # HTML 页面（无扩展名）
        html_record = URLRecord(
            id=1, url="https://example.com/article", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert html_record.get_file_extension() is None

        # PDF 文件
        pdf_record = URLRecord(
            id=2, url="https://example.com/document.pdf", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert pdf_record.get_file_extension() == "pdf"

        # 带查询参数的 URL
        query_record = URLRecord(
            id=3, url="https://example.com/file.jpg?size=large", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert query_record.get_file_extension() == "jpg"

        # 带片段的 URL
        fragment_record = URLRecord(
            id=4, url="https://example.com/page.html#section1", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert fragment_record.get_file_extension() == "html"

        # 空 URL
        empty_record = URLRecord(
            id=5, url="", title="Test",
            published=None, result="relevant", confidence="high"
        )
        assert empty_record.get_file_extension() is None

    def test_supported_content_type_check(self):
        """测试支持的内容类型检查"""
        # 支持的内容类型
        supported_urls = [
            "https://example.com/article",  # 无扩展名
            "https://example.com/page.html",  # HTML
            "https://example.com/article.htm",  # HTM
            "https://example.com/page.php",  # PHP
            "https://example.com/data.json",  # JSON
            "https://example.com/text.txt",  # TXT
            "https://example.com/readme.md",  # Markdown
        ]

        for i, url in enumerate(supported_urls):
            record = URLRecord(
                id=i, url=url, title="Test",
                published=None, result="relevant", confidence="high"
            )
            assert record.is_supported_content_type() is True, f"Should support {url}"

        # 不支持的内容类型
        unsupported_urls = [
            "https://example.com/audio.mp3",  # 音频
            "https://example.com/video.mp4",  # 视频
            "https://example.com/archive.zip",  # 压缩文件
            "https://example.com/app.exe",  # 可执行文件
            "https://example.com/document.pdf",  # PDF (根据配置可能不支持)
            "https://example.com/image.jpg",  # 图片
            "https://example.com/data.xlsx",  # Excel
        ]

        for i, url in enumerate(unsupported_urls):
            record = URLRecord(
                id=i + 100, url=url, title="Test",
                published=None, result="relevant", confidence="high"
            )
            assert record.is_supported_content_type() is False, f"Should not support {url}"


class TestURLLoader:
    """URLLoader 测试类"""

    def test_urlloader_initialization_with_path(self):
        """测试 URLLoader 初始化（提供路径）"""
        loader = URLLoader("/fake/path/to/db.sqlite")
        assert loader.db_path == "/fake/path/to/db.sqlite"
        assert loader.read_only is True

    def test_urlloader_initialization_no_path(self):
        """测试 URLLoader 初始化（无路径，应该报错）"""
        import os
        # 清除环境变量
        os.environ.pop('PHASE8_DB_PATH', None)
        os.environ.pop('DB_PATH', None)

        with pytest.raises(ValueError, match="Database path not provided"):
            URLLoader()

    def test_urlloader_initialization_with_env_var(self):
        """测试 URLLoader 初始化（使用环境变量）"""
        import os
        os.environ['PHASE8_DB_PATH'] = '/env/path/to/db.sqlite'

        try:
            loader = URLLoader()
            assert loader.db_path == '/env/path/to/db.sqlite'
        finally:
            os.environ.pop('PHASE8_DB_PATH', None)

    def test_urlloader_fallback_env_var(self):
        """测试 URLLoader 初始化（使用备用环境变量）"""
        import os
        os.environ.pop('PHASE8_DB_PATH', None)  # 清除主要环境变量
        os.environ['DB_PATH'] = '/fallback/path/to/db.sqlite'

        try:
            loader = URLLoader()
            assert loader.db_path == '/fallback/path/to/db.sqlite'
        finally:
            os.environ.pop('DB_PATH', None)

    def test_build_query_basic(self):
        """测试基础 SQL 查询构建"""
        loader = URLLoader("/fake/path")

        # 基础查询配置
        config = {
            'result': ['relevant'],
            'confidence': ['high'],
            'limit': 10
        }

        query_sql, params = loader._build_query(config)

        # 检查查询结构
        assert "SELECT id, title, url, published" in query_sql
        assert "stage1_result as result" in query_sql
        assert "stage1_confidence as confidence" in query_sql
        assert "FROM articles_index" in query_sql
        assert "WHERE" in query_sql
        assert "stage1_result IN (?)" in query_sql
        assert "stage1_confidence IN (?)" in query_sql
        assert "LIMIT ?" in query_sql

        # 检查参数
        assert params == ['relevant', 'high', 10]

    def test_build_query_multiple_values(self):
        """测试多值 SQL 查询构建"""
        loader = URLLoader("/fake/path")

        config = {
            'result': ['relevant', 'uncertain'],
            'confidence': ['high', 'medium'],
            'order_by': 'published',
            'order_direction': 'ASC'
        }

        query_sql, params = loader._build_query(config)

        # 检查 IN 子句
        assert "stage1_result IN (?,?)" in query_sql
        assert "stage1_confidence IN (?,?)" in query_sql
        assert "ORDER BY published IS NULL ASC, published ASC" in query_sql

        # 检查参数
        assert params == ['relevant', 'uncertain', 'high', 'medium']

    def test_build_query_string_conversion(self):
        """测试字符串值转换为列表"""
        loader = URLLoader("/fake/path")

        config = {
            'result': 'relevant',  # 字符串应该转换为列表
            'confidence': 'high'   # 字符串应该转换为列表
        }

        query_sql, params = loader._build_query(config)

        assert "stage1_result IN (?)" in query_sql
        assert "stage1_confidence IN (?)" in query_sql
        assert params == ['relevant', 'high']

    def test_build_query_published_after(self):
        """测试发布时间筛选"""
        loader = URLLoader("/fake/path")

        config = {
            'published_after': '2023-01-01',
            'result': ['relevant']
        }

        query_sql, params = loader._build_query(config)

        assert "published >= ?" in query_sql
        assert params == ['relevant', '2023-01-01']

    def test_build_query_no_conditions(self):
        """测试无筛选条件的查询"""
        loader = URLLoader("/fake/path")

        config = {
            'order_by': 'id',
            'order_direction': 'DESC'
        }

        query_sql, params = loader._build_query(config)

        # 不应该有 WHERE 子句
        assert "WHERE" not in query_sql
        assert "ORDER BY id DESC" in query_sql
        assert params == []

    def test_build_query_custom_order(self):
        """测试自定义排序"""
        loader = URLLoader("/fake/path")

        config = {
            'order_by': 'title',
            'order_direction': 'ASC'
        }

        query_sql, params = loader._build_query(config)

        # 非 published 字段不应该有 NULL 处理
        assert "ORDER BY title ASC" in query_sql
        assert "IS NULL" not in query_sql

    def test_build_query_case_insensitive_order_direction(self):
        """测试排序方向的大小写不敏感性"""
        loader = URLLoader("/fake/path")

        # 测试各种大小写组合
        test_cases = [
            ('asc', 'ASC'),
            ('desc', 'DESC'),
            ('ASC', 'ASC'),
            ('DESC', 'DESC'),
            ('Asc', 'ASC'),
            ('Desc', 'DESC'),
            ('aSc', 'ASC'),
            ('DeSc', 'DESC'),
        ]

        for input_direction, expected_direction in test_cases:
            config = {
                'order_by': 'published',
                'order_direction': input_direction
            }

            query_sql, params = loader._build_query(config)
            assert f"published {expected_direction}" in query_sql

    def test_build_query_invalid_order_direction(self):
        """测试无效的排序方向"""
        loader = URLLoader("/fake/path")

        config = {
            'order_by': 'published',
            'order_direction': 'INVALID'
        }

        query_sql, params = loader._build_query(config)
        # 无效的排序方向应该默认为 DESC
        assert "published DESC" in query_sql