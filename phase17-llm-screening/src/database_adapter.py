"""
Phase 17 LLM篩選模塊 - 數據庫適配器
與 Phase 16 SQLite 數據庫的接口層
"""

import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any

from .models import URLRecord, ScreeningResult


class DatabaseAdapter:
    """Phase 16 SQLite 數據庫接口"""

    def __init__(self, db_path: str, timeout: int = 30, max_retries: int = 3):
        """初始化數據庫連接

        Args:
            db_path: Phase 16 數據庫路徑
            timeout: 連接超時時間 (秒)
            max_retries: 最大重試次數
        """
        self.db_path = Path(db_path)
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger('database_adapter')

        # 驗證數據庫文件存在
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Phase 16 數據庫文件不存在: {self.db_path}\n"
                f"請確認 Phase 16 模塊已正確運行並生成數據庫文件"
            )

        # 測試連接
        self._test_connection()

    def _test_connection(self):
        """測試數據庫連接並驗證 schema"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 檢查 urls 表是否存在
                cursor.execute("""
                    SELECT name FROM sqlite_master
                    WHERE type='table' AND name='urls'
                """)

                if not cursor.fetchone():
                    raise ValueError(
                        "Phase 16 數據庫中找不到 urls 表\n"
                        "請確認數據庫是由 Phase 16 模塊生成的有效數據庫"
                    )

                # 檢查必要欄位
                cursor.execute("PRAGMA table_info(urls)")
                columns = {row[1] for row in cursor.fetchall()}

                required_columns = {'id', 'title', 'url', 'summary', 'published'}
                missing_columns = required_columns - columns

                if missing_columns:
                    raise ValueError(
                        f"urls 表缺少必要欄位: {missing_columns}\n"
                        f"Phase 16 數據庫 schema 可能已過時，請更新 Phase 16 模塊"
                    )

                self.logger.info("數據庫連接測試成功: %s", self.db_path)

        except Exception as e:
            self.logger.error("數據庫連接測試失敗: %s", e)
            raise

    def _get_connection(self) -> sqlite3.Connection:
        """獲取數據庫連接"""
        conn = sqlite3.connect(
            self.db_path,
            timeout=self.timeout,
            check_same_thread=False
        )

        # 設置 row factory 以便按欄位名訪問
        conn.row_factory = sqlite3.Row

        return conn

    def get_unscreened_urls(self, limit: Optional[int] = None) -> List[URLRecord]:
        """獲取未篩選的 URL 記錄

        Args:
            limit: 限制返回數量，None 表示不限制

        Returns:
            未篩選的 URL 記錄列表
        """
        query = """
            SELECT id, title, url, summary, published
            FROM urls
            WHERE (result IS NULL OR result = '')
              AND summary IS NOT NULL
              AND summary != ''
            ORDER BY published DESC
        """

        if limit is not None and limit >= 0:
            query += f" LIMIT {limit}"

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                rows = cursor.fetchall()

                records = []
                for row in rows:
                    # 處理 published 時間格式
                    published = row['published']
                    if isinstance(published, str):
                        # 嘗試解析常見的時間格式
                        try:
                            published = datetime.fromisoformat(published.replace('Z', '+00:00'))
                        except ValueError:
                            # 如果解析失敗，使用當前時間
                            published = datetime.now()
                    elif not isinstance(published, datetime):
                        published = datetime.now()

                    records.append(URLRecord(
                        id=row['id'],
                        title=row['title'] or '',
                        url=row['url'] or '',
                        summary=row['summary'] or '',
                        published=published
                    ))

                self.logger.info("讀取到 %d 筆未篩選 URL", len(records))
                return records

        except Exception as e:
            self.logger.error("讀取未篩選 URL 失敗: %s", e)
            raise

    def update_screening_results(self, results: List[ScreeningResult]) -> bool:
        """批次更新篩選結果

        Args:
            results: 篩選結果列表

        Returns:
            更新是否成功
        """
        if not results:
            self.logger.warning("沒有篩選結果需要更新")
            return True

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 先檢查是否有 result, confidence, evaluated_at 欄位
                cursor.execute("PRAGMA table_info(urls)")
                columns = {row[1] for row in cursor.fetchall()}

                # 確保必需欄位存在
                required_columns = {'result', 'confidence', 'evaluated_at'}
                missing_columns = required_columns - columns
                if missing_columns:
                    self._ensure_screening_columns(conn, missing_columns)
                    cursor.execute("PRAGMA table_info(urls)")
                    columns = {row[1] for row in cursor.fetchall()}

                # 動態構建 UPDATE 語句
                update_fields = []
                if 'result' in columns:
                    update_fields.append('result = ?')
                if 'confidence' in columns:
                    update_fields.append('confidence = ?')
                if 'evaluated_at' in columns:
                    update_fields.append('evaluated_at = ?')

                if not update_fields:
                    raise RuntimeError("無法更新篩選結果，缺少必要欄位 result/confidence/evaluated_at")

                query = f"""
                    UPDATE urls
                    SET {', '.join(update_fields)}
                    WHERE id = ?
                """

                # 準備批次更新數據
                update_data = []
                for result in results:
                    row_data = []
                    if 'result' in columns:
                        row_data.append(result.result)
                    if 'confidence' in columns:
                        row_data.append(result.confidence)
                    if 'evaluated_at' in columns:
                        row_data.append(result.evaluated_at.isoformat())
                    row_data.append(result.url_id)
                    update_data.append(tuple(row_data))

                # 執行批次更新
                cursor.executemany(query, update_data)
                conn.commit()

                updated_count = cursor.rowcount
                self.logger.info("成功更新 %d 筆篩選結果", updated_count)
                return True

        except Exception as e:
            self.logger.error("更新篩選結果失敗: %s", e)
            return False

    def _ensure_screening_columns(self, conn: sqlite3.Connection, missing_columns: Optional[set[str]] = None):
        """確保篩選相關欄位存在"""
        cursor = conn.cursor()

        target_columns = {
            'result': "ALTER TABLE urls ADD COLUMN result TEXT",
            'confidence': "ALTER TABLE urls ADD COLUMN confidence TEXT",
            'evaluated_at': "ALTER TABLE urls ADD COLUMN evaluated_at TEXT"
        }

        for column, statement in target_columns.items():
            if missing_columns and column not in missing_columns:
                continue
            try:
                cursor.execute(statement)
                self.logger.info("添加 %s 欄位", column)
            except sqlite3.OperationalError:
                # 欄位已存在或資料庫不允許修改
                continue

        conn.commit()

    def get_screening_stats(self) -> Dict[str, int]:
        """獲取篩選統計數據

        Returns:
            包含各種統計數據的字典
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 總 URL 數量
                cursor.execute("SELECT COUNT(*) FROM urls")
                total_urls = cursor.fetchone()[0]

                # 有摘要的 URL 數量
                cursor.execute("""
                    SELECT COUNT(*) FROM urls
                    WHERE summary IS NOT NULL AND summary != ''
                """)
                urls_with_summary = cursor.fetchone()[0]

                # 未篩選數量
                cursor.execute("""
                    SELECT COUNT(*) FROM urls
                    WHERE (result IS NULL OR result = '')
                      AND summary IS NOT NULL AND summary != ''
                """)
                unscreened_count = cursor.fetchone()[0]

                # 已篩選數量
                cursor.execute("""
                    SELECT COUNT(*) FROM urls
                    WHERE result IS NOT NULL AND result != ''
                """)
                screened_count = cursor.fetchone()[0]

                # 各分類統計
                stats = {
                    'total_urls': total_urls,
                    'urls_with_summary': urls_with_summary,
                    'unscreened_count': unscreened_count,
                    'screened_count': screened_count,
                    'relevant_count': 0,
                    'irrelevant_count': 0,
                    'uncertain_count': 0
                }

                # 分類統計 (如果 result 欄位存在)
                try:
                    cursor.execute("""
                        SELECT result, COUNT(*)
                        FROM urls
                        WHERE result IS NOT NULL AND result != ''
                        GROUP BY result
                    """)

                    for row in cursor.fetchall():
                        result_type = row[0]
                        count = row[1]
                        if result_type == 'relevant':
                            stats['relevant_count'] = count
                        elif result_type == 'irrelevant':
                            stats['irrelevant_count'] = count
                        elif result_type == 'uncertain':
                            stats['uncertain_count'] = count

                except sqlite3.OperationalError:
                    # result 欄位不存在
                    pass

                return stats

        except Exception as e:
            self.logger.error("獲取統計數據失敗: %s", e)
            return {
                'total_urls': 0,
                'urls_with_summary': 0,
                'unscreened_count': 0,
                'screened_count': 0,
                'relevant_count': 0,
                'irrelevant_count': 0,
                'uncertain_count': 0
            }

    def count_unscreened_urls(self) -> int:
        """獲取未篩選 URL 數量"""
        stats = self.get_screening_stats()
        return stats['unscreened_count']

    def count_screened_urls(self) -> int:
        """獲取已篩選 URL 數量"""
        stats = self.get_screening_stats()
        return stats['screened_count']

    def get_screening_breakdown(self) -> Dict[str, int]:
        """獲取篩選結果分類統計"""
        stats = self.get_screening_stats()
        return {
            'relevant': stats['relevant_count'],
            'irrelevant': stats['irrelevant_count'],
            'uncertain': stats['uncertain_count']
        }
