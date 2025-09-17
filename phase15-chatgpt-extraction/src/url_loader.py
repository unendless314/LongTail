"""
Phase 14 URL Loader
从 Phase 8 数据库加载 URL 记录，包含 URLRecord 数据结构定义
统一的 SQLite 数据访问层，支持多种查询模式和性能优化
"""

import sqlite3
import logging
import os
from typing import Optional, List, Any
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass


@dataclass
class URLRecord:
    """
    Phase 8 数据库中的 URL 记录
    直接对应 SQLite 表结构字段
    """
    id: int                         # 数据库主键 ID
    url: str                        # 目标 URL
    title: str                      # 文章标题
    published: Optional[datetime]   # 发布时间（用于筛选和排序）
    result: str                     # AI 分类结果：relevant/irrelevant/uncertain/error
    confidence: str                 # AI 分类置信度：high/medium/low/unknown

    def __str__(self) -> str:
        """友好的字符串表示"""
        pub_date = self.published.strftime("%Y-%m-%d") if self.published else "Unknown"
        return f"URLRecord(id={self.id}, result={self.result}, confidence={self.confidence}, published={pub_date})"

    def is_valid_url(self) -> bool:
        """
        检查 URL 是否有效

        Returns:
            True 如果 URL 格式有效
        """
        if not self.url or not isinstance(self.url, str):
            return False

        # 基本 URL 格式检查
        return (self.url.startswith(('http://', 'https://')) and
                len(self.url) > 10 and
                '.' in self.url)

    def get_file_extension(self) -> Optional[str]:
        """
        获取 URL 的文件扩展名

        Returns:
            文件扩展名（小写），如果没有则返回 None
        """
        if not self.url:
            return None

        # 移除查询参数和片段
        url_path = self.url.split('?')[0].split('#')[0]

        # 从路径中提取文件名部分
        if '/' in url_path:
            filename = url_path.split('/')[-1]
        else:
            filename = url_path

        # 提取扩展名
        if '.' in filename and not filename.startswith('.'):
            extension = filename.split('.')[-1].lower()
            # 确保扩展名是有效的（不包含特殊字符）
            if extension.isalnum():
                return extension

        return None

    def is_supported_content_type(self) -> bool:
        """
        检查是否为支持的内容类型

        Returns:
            True 如果是支持的内容类型
        """
        extension = self.get_file_extension()

        if extension is None:
            return True  # 无扩展名，假设是网页内容

        # 不支持的文件类型
        unsupported_extensions = {
            # 音频文件
            'mp3', 'wav', 'ogg', 'flac', 'aac', 'm4a', 'wma',
            # 视频文件
            'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mkv', '3gp',
            # 压缩文件
            'zip', 'rar', '7z', 'tar', 'gz', 'bz2', 'xz',
            # 可执行文件
            'exe', 'msi', 'dmg', 'pkg', 'deb', 'rpm',
            # 二进制文件
            'bin', 'iso', 'img',
            # 文档文件
            'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
            # 图片文件
            'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'svg',
        }

        return extension not in unsupported_extensions


# Register explicit adapters/converters for SQLite datetime handling (Python 3.12+)
def _adapt_datetime(dt: datetime) -> str:
    """将 datetime 转换为 SQLite 存储格式"""
    return dt.isoformat(sep=" ")


def _convert_timestamp(val: bytes) -> datetime:
    """将 SQLite 时间戳转换为 datetime"""
    s = val.decode()
    # 支持 Z 后缀的时间格式
    s = s.replace('Z', '+00:00')
    return datetime.fromisoformat(s)


# 注册 SQLite 类型转换器
sqlite3.register_adapter(datetime, _adapt_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_timestamp)


class URLLoader:
    """
    URL 加载器 - Phase 14 版本
    专用于从 Phase 8 数据库读取和筛选 URL 记录
    """

    def __init__(self, db_path: Optional[str] = None, *, read_only: bool = True):
        """
        初始化 URL 加载器

        Args:
            db_path: 数据库路径，None 时使用环境变量
            read_only: 是否以只读模式打开数据库
        """
        self.db_path = db_path or os.getenv('PHASE8_DB_PATH') or os.getenv('DB_PATH')
        if not self.db_path:
            raise ValueError("Database path not provided. Set PHASE8_DB_PATH environment variable or pass db_path parameter.")

        self.read_only = read_only
        self._connection = None
        # 注意：日志器应该在主程序中统一初始化后再使用
        self.logger = logging.getLogger(__name__)

    def __enter__(self):
        """上下文管理器入口：建立数据库连接"""
        if self._connection is not None:
            return self

        # 验证数据库文件存在
        if not Path(self.db_path).exists():
            raise ValueError(f"Database not found at: {self.db_path}")

        try:
            # 以只读模式打开数据库（防止意外修改）
            if self.read_only:
                db_uri = f"file:{Path(self.db_path).resolve()}?mode=ro"
                self._connection = sqlite3.connect(
                    db_uri,
                    uri=True,
                    check_same_thread=False,
                    detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                )
            else:
                self._connection = sqlite3.connect(
                    self.db_path,
                    check_same_thread=False,
                    detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                )

            self._connection.row_factory = sqlite3.Row

            # 验证表结构
            self._validate_schema()

            self.logger.debug(f"Connected to database: {self.db_path}")

        except sqlite3.Error as e:
            self.logger.error(f"Database connection failed: {e}")
            raise ValueError(f"Database connection error: {e}")

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出：关闭数据库连接"""
        if self._connection:
            self._connection.close()
            self._connection = None
            self.logger.debug("Database connection closed")

    def _validate_schema(self) -> None:
        """
        验证数据库表结构

        Raises:
            ValueError: 如果表结构不符合预期
        """
        try:
            cursor = self._connection.cursor()

            # 检查 articles_index 表是否存在
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='articles_index'"
            )
            if not cursor.fetchone():
                raise ValueError("Required table 'articles_index' not found")

            # 检查必需字段
            cursor.execute("PRAGMA table_info(articles_index)")
            columns = [row[1] for row in cursor.fetchall()]

            required_columns = {'id', 'title', 'url', 'published', 'stage1_result', 'stage1_confidence'}
            missing_columns = required_columns - set(columns)

            if missing_columns:
                raise ValueError(f"Missing required columns in articles_index: {missing_columns}")

        except sqlite3.Error as e:
            self.logger.error(f"Schema validation failed: {e}")
            raise ValueError(f"Database schema validation error: {e}")

    def _map_row_to_record(self, row: sqlite3.Row) -> URLRecord:
        """
        将数据库行映射到 URLRecord

        Args:
            row: SQLite 查询结果行

        Returns:
            URLRecord 实例
        """
        published = row['published']
        if published and isinstance(published, str):
            # 如果 published 以字符串形式存储，转换为 datetime
            try:
                published = datetime.fromisoformat(published.replace('Z', '+00:00'))
            except ValueError:
                published = None

        return URLRecord(
            id=row['id'],
            title=row['title'] or '',
            url=row['url'] or '',
            published=published,
            result=row['result'] or '',  # 使用 SQL 别名
            confidence=row['confidence'] or ''  # 使用 SQL 别名
        )

    def load_urls(self, query_config: dict) -> List[URLRecord]:
        """
        根据配置加载 URL 记录

        Args:
            query_config: 查询配置字典

        Returns:
            符合条件的 URLRecord 列表

        Raises:
            ValueError: 数据库连接或查询失败
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")

        import time
        start_time = time.time()

        try:
            # 构建动态查询
            query_sql, params = self._build_query(query_config)

            self.logger.debug(f"Executing query with {len(params)} parameters")
            self.logger.debug(f"SQL: {query_sql}")

            # 执行查询
            cursor = self._connection.cursor()
            query_start = time.time()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            query_time = time.time() - query_start

            self.logger.info(f"Query executed in {query_time:.3f}s, fetched {len(rows)} raw records")

            # 处理结果统计
            processing_stats = {
                'total_raw': len(rows),
                'invalid_urls': 0,
                'unsupported_types': 0,
                'valid_records': 0
            }

            # 映射结果并过滤
            records = []
            for i, row in enumerate(rows):
                try:
                    record = self._map_row_to_record(row)

                    # URL 有效性检查
                    if not record.is_valid_url():
                        processing_stats['invalid_urls'] += 1
                        self.logger.debug(f"Skipping invalid URL (ID: {record.id}): {record.url[:50]}...")
                        continue

                    # 内容类型检查
                    if not record.is_supported_content_type():
                        processing_stats['unsupported_types'] += 1
                        self.logger.debug(f"Skipping unsupported content type (ID: {record.id}): {record.get_file_extension()}")
                        continue

                    records.append(record)
                    processing_stats['valid_records'] += 1

                except Exception as e:
                    self.logger.warning(f"Failed to process row {i}: {e}")
                    continue

            # 总处理时间
            total_time = time.time() - start_time

            # 记录详细统计信息（避免 0 除錯誤）
            self.logger.info(f"Processing completed in {total_time:.3f}s:")
            self.logger.info(f"  Raw records: {processing_stats['total_raw']}")
            self.logger.info(f"  Valid URLs: {processing_stats['valid_records']}")
            self.logger.info(f"  Invalid URLs: {processing_stats['invalid_urls']}")
            self.logger.info(f"  Unsupported types: {processing_stats['unsupported_types']}")
            success_rate = (
                (processing_stats['valid_records'] / processing_stats['total_raw'] * 100)
                if processing_stats['total_raw'] > 0 else 0.0
            )
            self.logger.info(f"  Success rate: {success_rate:.1f}%")

            return records

        except sqlite3.OperationalError as e:
            if "database is locked" in str(e).lower():
                self.logger.error("Database is locked. Retry after a moment.")
                raise ValueError("Database is currently locked by another process")
            else:
                self.logger.error(f"Database operational error: {e}")
                raise ValueError(f"Database operational error: {e}")

        except sqlite3.Error as e:
            self.logger.error(f"Database error during query execution: {e}")
            raise ValueError(f"Database query error: {e}")

        except Exception as e:
            self.logger.error(f"Unexpected error during URL loading: {e}")
            raise ValueError(f"Unexpected error: {e}")

    def _build_query(self, config: dict) -> tuple[str, list]:
        """
        根据配置构建动态 SQL 查询

        Args:
            config: 查询配置

        Returns:
            (SQL查询字符串, 参数列表)
        """
        # 基础查询
        base_sql = """
            SELECT id, title, url, published,
                   stage1_result as result,
                   stage1_confidence as confidence
            FROM articles_index
        """

        conditions = []
        params = []

        # 结果类型筛选
        if result_types := config.get('result'):
            if isinstance(result_types, str):
                result_types = [result_types]

            placeholders = ','.join('?' * len(result_types))
            conditions.append(f"stage1_result IN ({placeholders})")
            params.extend(result_types)

        # 置信度筛选
        if confidence_levels := config.get('confidence'):
            if isinstance(confidence_levels, str):
                confidence_levels = [confidence_levels]

            placeholders = ','.join('?' * len(confidence_levels))
            conditions.append(f"stage1_confidence IN ({placeholders})")
            params.extend(confidence_levels)

        # 发布时间筛选
        if published_after := config.get('published_after'):
            conditions.append("published >= ?")
            params.append(published_after)

        if published_before := config.get('published_before'):
            conditions.append("published <= ?")
            params.append(published_before)

        # 构建完整查询
        if conditions:
            query_sql = base_sql + " WHERE " + " AND ".join(conditions)
        else:
            query_sql = base_sql

        # 排序
        order_by = config.get('order_by', 'published')
        order_direction = config.get('order_direction', 'DESC').upper()  # 正规化为大写

        # 验证排序方向
        if order_direction not in ('ASC', 'DESC'):
            self.logger.warning(f"Invalid order_direction '{order_direction}', using DESC")
            order_direction = 'DESC'

        # 处理 NULL 值排序
        if order_by == 'published':
            query_sql += f" ORDER BY {order_by} IS NULL ASC, {order_by} {order_direction}"
        else:
            query_sql += f" ORDER BY {order_by} {order_direction}"

        # 限制数量
        if limit := config.get('limit'):
            query_sql += " LIMIT ?"
            params.append(limit)

        return query_sql, params

    def query_sample(self, result: str = "relevant", limit: int = 10) -> List[URLRecord]:
        """
        随机抽样查询 - Phase 14 版本

        Args:
            result: 筛选结果类型 ("relevant", "irrelevant", "uncertain", "error")
            limit: 抽样数量

        Returns:
            随机抽样的 URLRecord 列表

        Raises:
            ValueError: 数据库连接或查询失败
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")

        import time
        start_time = time.time()

        try:
            # 随机抽样查询
            query_sql = """
                SELECT id, title, url, published,
                       stage1_result as result,
                       stage1_confidence as confidence
                FROM articles_index
                WHERE stage1_result = ?
                ORDER BY RANDOM()
                LIMIT ?
            """

            params = [result, limit]

            self.logger.debug(f"Random sampling: result='{result}', limit={limit}")

            # 执行查询
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()

            # 映射结果并过滤
            records = []
            for row in rows:
                try:
                    record = self._map_row_to_record(row)

                    # 应用基本验证
                    if record.is_valid_url() and record.is_supported_content_type():
                        records.append(record)

                except Exception as e:
                    self.logger.warning(f"Failed to process sample row: {e}")
                    continue

            query_time = time.time() - start_time
            self.logger.info(f"Random sample completed in {query_time:.3f}s: {len(records)} valid records from {len(rows)} fetched")

            return records

        except sqlite3.Error as e:
            self.logger.error(f"Random sampling failed: {e}")
            raise ValueError(f"Database query error: {e}")

    def query_by_id(self, article_id: int) -> Optional[URLRecord]:
        """
        依据文章 ID 查询单一记录 - Phase 14 版本

        Args:
            article_id: 文章 ID

        Returns:
            URLRecord 实例如果找到，否则返回 None

        Raises:
            ValueError: 数据库连接或查询失败
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")

        try:
            # 依 ID 查询
            query_sql = """
                SELECT id, title, url, published,
                       stage1_result as result,
                       stage1_confidence as confidence
                FROM articles_index
                WHERE id = ?
            """

            params = [article_id]

            self.logger.debug(f"Querying by ID: {article_id}")

            # 执行查询
            cursor = self._connection.cursor()
            cursor.execute(query_sql, params)
            row = cursor.fetchone()

            if row:
                try:
                    record = self._map_row_to_record(row)
                    self.logger.debug(f"Found record by ID {article_id}: {record.title[:50]}...")
                    return record
                except Exception as e:
                    self.logger.warning(f"Failed to process record ID {article_id}: {e}")
                    return None
            else:
                self.logger.debug(f"No record found for ID: {article_id}")
                return None

        except sqlite3.Error as e:
            self.logger.error(f"Query by ID failed: {e}")
            raise ValueError(f"Database query error: {e}")

    def get_stats(self) -> dict:
        """
        获取数据库统计信息

        Returns:
            包含各种统计信息的字典

        Raises:
            ValueError: 数据库连接失败
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")

        try:
            cursor = self._connection.cursor()
            stats = {}

            # 总记录数
            cursor.execute("SELECT COUNT(*) FROM articles_index")
            stats['total_records'] = cursor.fetchone()[0]

            # 按结果类型分组统计
            cursor.execute("""
                SELECT stage1_result, COUNT(*)
                FROM articles_index
                GROUP BY stage1_result
            """)
            stats['by_result'] = dict(cursor.fetchall())

            # 按信心度分组统计
            cursor.execute("""
                SELECT stage1_confidence, COUNT(*)
                FROM articles_index
                GROUP BY stage1_confidence
            """)
            stats['by_confidence'] = dict(cursor.fetchall())

            # 最新和最旧的记录
            cursor.execute("""
                SELECT MIN(published), MAX(published)
                FROM articles_index
                WHERE published IS NOT NULL
            """)
            date_range = cursor.fetchone()
            if date_range[0] and date_range[1]:
                stats['date_range'] = {
                    'earliest': date_range[0],
                    'latest': date_range[1]
                }

            self.logger.debug(f"Database stats collected: {stats['total_records']} total records")
            return stats

        except sqlite3.Error as e:
            self.logger.error(f"Failed to collect database stats: {e}")
            raise ValueError(f"Database query error: {e}")

    def test_connection(self) -> bool:
        """
        测试数据库连接和基本查询

        Returns:
            True 如果连接和查询正常

        Raises:
            ValueError: 连接或查询失败
        """
        if self._connection is None:
            raise ValueError("Database not connected. Use within context manager.")

        try:
            cursor = self._connection.cursor()

            # 测试基本查询
            cursor.execute("SELECT COUNT(*) FROM articles_index LIMIT 1")
            count = cursor.fetchone()[0]

            # 测试表结构
            cursor.execute("PRAGMA table_info(articles_index)")
            columns = cursor.fetchall()

            self.logger.info(f"Connection test passed: {count} records, {len(columns)} columns")
            return True

        except sqlite3.Error as e:
            self.logger.error(f"Connection test failed: {e}")
            raise ValueError(f"Database connection test failed: {e}")
