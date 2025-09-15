"""
Integration Tests for Phase 14
测试 ConfigManager + URLLoader 的完整集成
"""

import os
import pytest
import tempfile
import sqlite3
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

# 添加 src 目录到 Python 路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from config_manager import ConfigManager
from url_loader import URLLoader, URLRecord
from logging_utils import setup_phase14_logging, get_logger


class TestPhase14Integration:
    """Phase 14 集成测试类"""

    def setup_method(self):
        """每个测试方法前的设置"""
        # 保存原始环境变量
        self.original_env = {}
        env_vars_to_clear = [
            'GEMINI_API_KEY', 'PHASE8_DB_PATH', 'DB_PATH',
            'GEMINI_MODEL', 'TIMEOUT_SECONDS', 'MAX_RETRIES',
            'OUTPUT_DIR', 'BATCH_SIZE', 'LOG_LEVEL'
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

    def create_test_database(self, db_path: str) -> None:
        """创建测试数据库"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # 创建 articles_index 表
        cursor.execute("""
            CREATE TABLE articles_index (
                id INTEGER PRIMARY KEY,
                title TEXT,
                url TEXT,
                published TEXT,
                stage1_result TEXT,
                stage1_confidence TEXT
            )
        """)

        # 插入测试数据
        test_data = [
            (1, "Bitcoin Reaches New High", "https://example.com/bitcoin-high", "2023-12-01", "relevant", "high"),
            (2, "Ethereum Update News", "https://example.com/eth-update", "2023-12-02", "relevant", "medium"),
            (3, "Random Tech News", "https://example.com/tech", "2023-12-03", "irrelevant", "low"),
            (4, "DeFi Protocol Launch", "https://example.com/defi", "2023-12-04", "relevant", "high"),
            (5, "Podcast Episode", "https://example.com/podcast.mp3", "2023-12-05", "relevant", "medium"),
            (6, "Invalid URL", "not-a-url", "2023-12-06", "error", "unknown"),
            (7, "Uncertain Article", "https://example.com/uncertain", "2023-12-07", "uncertain", "medium"),
            (8, "PDF Document", "https://example.com/doc.pdf", "2023-12-08", "relevant", "high"),
        ]

        cursor.executemany("""
            INSERT INTO articles_index (id, title, url, published, stage1_result, stage1_confidence)
            VALUES (?, ?, ?, ?, ?, ?)
        """, test_data)

        conn.commit()
        conn.close()

    @patch('config_manager.load_dotenv')
    def test_config_manager_url_loader_integration(self, mock_load_dotenv):
        """测试 ConfigManager 和 URLLoader 的完整集成"""
        mock_load_dotenv.return_value = None

        # 创建临时配置文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as config_file:
            config_file.write("""
gemini:
  api_key: test_api_key
  model: gemini-2.5-flash
  timeout: 120

query:
  result: ["relevant"]
  confidence: ["high", "medium"]
  limit: 5
  order_by: published
  order_direction: DESC

output:
  markdown_dir: data/output/markdown
  logs_dir: data/output/logs

logging:
  level: INFO
""")
            config_file.flush()

            # 创建临时数据库
            with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as db_file:
                db_path = db_file.name

            try:
                # 创建测试数据库
                self.create_test_database(db_path)

                # 测试配置管理器
                config_manager = ConfigManager(config_file.name)

                # 测试日志初始化
                setup_phase14_logging(config_manager, enable_file_logging=False)
                logger = get_logger('test_integration')

                # 测试各种配置获取
                gemini_config = config_manager.get_gemini_config()
                assert gemini_config['api_key'] == 'test_api_key'
                assert gemini_config['model'] == 'gemini-2.5-flash'

                query_config = config_manager.get_query_config()
                assert query_config['result'] == ["relevant"]
                assert query_config['confidence'] == ["high", "medium"]
                assert query_config['limit'] == 5

                # 测试 URL Loader
                with URLLoader(db_path) as loader:
                    # 测试连接
                    assert loader.test_connection() == True

                    # 测试统计信息
                    stats = loader.get_stats()
                    assert stats['total_records'] == 8
                    assert stats['by_result']['relevant'] == 5
                    assert stats['by_result']['irrelevant'] == 1

                    # 测试基本查询
                    records = loader.load_urls(query_config)

                    # 验证结果
                    assert len(records) <= 5  # 受 limit 限制
                    for record in records:
                        assert record.result == "relevant"
                        assert record.confidence in ["high", "medium"]
                        assert record.is_valid_url() == True
                        assert record.is_supported_content_type() == True

                    logger.info(f"Integration test passed: loaded {len(records)} records")

            finally:
                # 清理临时文件
                os.unlink(config_file.name)
                os.unlink(db_path)

    def test_url_loader_advanced_queries(self):
        """测试 URLLoader 的高级查询功能"""
        # 创建临时数据库
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as db_file:
            db_path = db_file.name

        try:
            self.create_test_database(db_path)

            with URLLoader(db_path) as loader:
                # 测试随机抽样
                sample_records = loader.query_sample(result="relevant", limit=3)
                assert len(sample_records) <= 3
                assert all(record.result == "relevant" for record in sample_records)

                # 测试按 ID 查询
                record = loader.query_by_id(1)
                assert record is not None
                assert record.id == 1
                assert record.title == "Bitcoin Reaches New High"

                # 测试不存在的 ID
                record = loader.query_by_id(999)
                assert record is None

                # 测试各种查询条件
                test_configs = [
                    # 只查询高信心度
                    {
                        'result': ['relevant'],
                        'confidence': ['high'],
                        'limit': 10
                    },
                    # 查询多种结果类型
                    {
                        'result': ['relevant', 'uncertain'],
                        'confidence': ['high', 'medium'],
                        'limit': 5
                    },
                    # 按日期排序
                    {
                        'result': ['relevant'],
                        'order_by': 'published',
                        'order_direction': 'ASC',
                        'limit': 3
                    }
                ]

                for config in test_configs:
                    records = loader.load_urls(config)
                    assert isinstance(records, list)
                    # 所有记录都应该通过验证
                    for record in records:
                        assert record.is_valid_url() == True
                        assert record.is_supported_content_type() == True

        finally:
            os.unlink(db_path)

    def test_url_loader_error_handling(self):
        """测试 URLLoader 的错误处理"""
        # 测试不存在的数据库
        with pytest.raises(ValueError, match="Database not found"):
            with URLLoader("/nonexistent/path.db"):
                pass

        # 测试连接外使用
        loader = URLLoader("/fake/path.db")
        with pytest.raises(ValueError, match="Database not connected"):
            loader.load_urls({})

    def test_empty_database_no_division_by_zero(self):
        """空表時不應導致除以零錯誤，並返回空清單"""
        # 建立只有 schema 無資料的臨時 DB
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as db_file:
            db_path = db_file.name

        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE articles_index (
                    id INTEGER PRIMARY KEY,
                    title TEXT,
                    url TEXT,
                    published TEXT,
                    stage1_result TEXT,
                    stage1_confidence TEXT
                )
                """
            )
            conn.commit()
            conn.close()

            with URLLoader(db_path) as loader:
                records = loader.load_urls({'result': ['relevant'], 'limit': 5})
                assert records == []

        finally:
            os.unlink(db_path)

    def test_url_record_validation(self):
        """测试 URLRecord 的数据验证功能"""
        # 测试有效记录
        valid_record = URLRecord(
            id=1,
            url="https://example.com/article",
            title="Test Article",
            published=datetime(2023, 12, 1),
            result="relevant",
            confidence="high"
        )

        assert valid_record.is_valid_url() == True
        assert valid_record.is_supported_content_type() == True
        assert valid_record.get_file_extension() is None

        # 测试无效 URL
        invalid_url_record = URLRecord(
            id=2,
            url="not-a-url",
            title="Invalid URL",
            published=datetime(2023, 12, 1),
            result="error",
            confidence="unknown"
        )

        assert invalid_url_record.is_valid_url() == False

        # 测试不支持的文件类型
        unsupported_record = URLRecord(
            id=3,
            url="https://example.com/audio.mp3",
            title="Audio File",
            published=datetime(2023, 12, 1),
            result="relevant",
            confidence="medium"
        )

        assert unsupported_record.is_valid_url() == True
        assert unsupported_record.is_supported_content_type() == False
        assert unsupported_record.get_file_extension() == "mp3"

    def test_performance_benchmarks(self):
        """测试性能基准"""
        # 创建较大的测试数据库
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as db_file:
            db_path = db_file.name

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # 创建表
            cursor.execute("""
                CREATE TABLE articles_index (
                    id INTEGER PRIMARY KEY,
                    title TEXT,
                    url TEXT,
                    published TEXT,
                    stage1_result TEXT,
                    stage1_confidence TEXT
                )
            """)

            # 插入大量测试数据
            test_data = []
            for i in range(1000):
                test_data.append((
                    i + 1,
                    f"Article {i + 1}",
                    f"https://example.com/article-{i + 1}",
                    f"2023-12-{(i % 30) + 1:02d}",
                    "relevant" if i % 3 == 0 else ("irrelevant" if i % 3 == 1 else "uncertain"),
                    "high" if i % 2 == 0 else "medium"
                ))

            cursor.executemany("""
                INSERT INTO articles_index (id, title, url, published, stage1_result, stage1_confidence)
                VALUES (?, ?, ?, ?, ?, ?)
            """, test_data)

            conn.commit()
            conn.close()

            # 性能测试
            import time

            with URLLoader(db_path) as loader:
                # 测试大量数据查询性能
                start_time = time.time()

                config = {
                    'result': ['relevant'],
                    'limit': 500
                }

                records = loader.load_urls(config)
                query_time = time.time() - start_time

                # 验证性能指标
                assert query_time < 5.0  # 查询应该在 5 秒内完成
                assert len(records) <= 500
                assert len(records) > 0

                # 测试统计查询性能
                start_time = time.time()
                stats = loader.get_stats()
                stats_time = time.time() - start_time

                assert stats_time < 1.0  # 统计查询应该在 1 秒内完成
                assert stats['total_records'] == 1000

        finally:
            os.unlink(db_path)
