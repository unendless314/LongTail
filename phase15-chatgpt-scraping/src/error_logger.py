"""
Phase 14 Error Logger
月度錯誤日誌管理、錯誤分類和統計分析
"""

import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List
from collections import defaultdict, Counter
import json

from utils import ensure_directory

logger = logging.getLogger(__name__)


class ErrorLogger:
    """
    錯誤日誌管理器
    負責月度錯誤日誌記錄、分類和統計分析
    """

    # 錯誤類型分類
    ERROR_CATEGORIES = {
        # API 相關錯誤
        'API_TIMEOUT': 'API 請求超時',
        'API_RATE_LIMIT': 'API 頻率限制',
        'API_AUTH_ERROR': 'API 認證失敗',
        'API_SERVER_ERROR': 'API 伺服器錯誤',
        'API_NETWORK_ERROR': 'API 網路錯誤',

        # 內容相關錯誤
        'INVALID_RESPONSE': 'AI 回應格式錯誤',
        'CONTENT_QUALITY_LOW': '內容品質不符合要求',
        'YAML_PARSE_ERROR': 'YAML frontmatter 解析錯誤',
        'CONTENT_TOO_SHORT': '內容長度不足',

        # URL 相關錯誤
        'URL_INACCESSIBLE': 'URL 無法訪問',
        'URL_NOT_FOUND': 'URL 不存在 (404)',
        'URL_TIMEOUT': 'URL 訪問超時',
        'UNSUPPORTED_FILE_TYPE': '不支援的檔案類型',

        # 檔案系統錯誤
        'FILE_WRITE_ERROR': '檔案寫入失敗',
        'FILE_PERMISSION_ERROR': '檔案權限錯誤',
        'DISK_SPACE_ERROR': '磁碟空間不足',

        # 系統錯誤
        'UNEXPECTED_ERROR': '未預期的系統錯誤',
        'PROCESSING_FAILED': '處理流程失敗',
        'CONFIG_ERROR': '配置錯誤'
    }

    # 可重試的錯誤類型
    RETRYABLE_ERRORS = {
        'API_TIMEOUT',
        'API_RATE_LIMIT',
        'API_SERVER_ERROR',
        'API_NETWORK_ERROR',
        'URL_TIMEOUT'
    }

    def __init__(self, logs_dir: str = "data/output/logs"):
        """
        初始化錯誤日誌管理器

        Args:
            logs_dir: 日誌輸出目錄
        """
        self.logs_dir = Path(logs_dir)
        ensure_directory(self.logs_dir)

        # 錯誤統計
        self.error_stats = defaultdict(int)
        self.monthly_stats = defaultdict(lambda: defaultdict(int))
        self.session_errors = []

        logger.info(f"ErrorLogger initialized: logs_dir={self.logs_dir}")

    def log_error(self, url_id: int, error_type: str, url: str,
                  message: str, additional_data: Optional[Dict] = None):
        """
        記錄錯誤到月度日誌

        Args:
            url_id: URL 記錄 ID
            error_type: 錯誤類型 (ERROR_CATEGORIES 中的 key)
            url: 發生錯誤的 URL
            message: 詳細錯誤訊息
            additional_data: 額外的錯誤資料 (可選)
        """
        try:
            timestamp = datetime.now(timezone.utc)

            # 驗證錯誤類型
            if error_type not in self.ERROR_CATEGORIES:
                logger.warning(f"Unknown error type: {error_type}, using UNEXPECTED_ERROR")
                error_type = 'UNEXPECTED_ERROR'

            # 格式化錯誤記錄
            error_record = self._format_error_record(
                timestamp, url_id, error_type, url, message, additional_data
            )

            # 寫入月度日誌檔案
            monthly_log_path = self._get_monthly_log_path(timestamp)
            self._write_to_monthly_log(monthly_log_path, error_record)

            # 更新統計
            self._update_statistics(timestamp, error_type)

            # 記錄到會話錯誤列表
            self.session_errors.append({
                'timestamp': timestamp,
                'url_id': url_id,
                'error_type': error_type,
                'url': url,
                'message': message,
                'additional_data': additional_data or {}
            })

            logger.debug(f"Error logged: URL {url_id} - {error_type}")

        except Exception as e:
            logger.error(f"Failed to log error for URL {url_id}: {e}", exc_info=True)

    def _format_error_record(self, timestamp: datetime, url_id: int,
                           error_type: str, url: str, message: str,
                           additional_data: Optional[Dict] = None) -> str:
        """
        格式化錯誤記錄

        Args:
            timestamp: 錯誤發生時間
            url_id: URL ID
            error_type: 錯誤類型
            url: URL
            message: 錯誤訊息
            additional_data: 額外資料

        Returns:
            格式化的錯誤記錄字串
        """
        # 基本格式: 時間戳 | URL_ID | 錯誤類型 | URL | 訊息
        record = (
            f"{timestamp.isoformat()} | "
            f"URL_ID:{url_id} | "
            f"{error_type} | "
            f"{url} | "
            f"{message}"
        )

        # 如果有額外資料，轉換為 JSON 附加
        if additional_data:
            try:
                additional_json = json.dumps(additional_data, ensure_ascii=False, separators=(',', ':'))
                record += f" | DATA:{additional_json}"
            except Exception as e:
                logger.warning(f"Failed to serialize additional_data: {e}")

        return record

    def _get_monthly_log_path(self, timestamp: datetime) -> Path:
        """
        獲取月度日誌檔案路徑

        Args:
            timestamp: 時間戳

        Returns:
            月度日誌檔案路徑
        """
        month_str = timestamp.strftime('%Y-%m')
        return self.logs_dir / f"{month_str}-errors.log"

    def _write_to_monthly_log(self, log_path: Path, error_record: str):
        """
        寫入月度日誌檔案

        Args:
            log_path: 日誌檔案路徑
            error_record: 錯誤記錄字串
        """
        try:
            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(error_record + '\n')
        except Exception as e:
            logger.error(f"Failed to write to monthly log {log_path}: {e}")

    def _update_statistics(self, timestamp: datetime, error_type: str):
        """
        更新錯誤統計

        Args:
            timestamp: 錯誤時間
            error_type: 錯誤類型
        """
        # 總體統計
        self.error_stats[error_type] += 1

        # 月度統計
        month_key = timestamp.strftime('%Y-%m')
        self.monthly_stats[month_key][error_type] += 1

    def is_retryable_error(self, error_type: str) -> bool:
        """
        判斷錯誤是否值得重試

        Args:
            error_type: 錯誤類型

        Returns:
            是否值得重試
        """
        return error_type in self.RETRYABLE_ERRORS

    def get_error_description(self, error_type: str) -> str:
        """
        獲取錯誤類型的中文描述

        Args:
            error_type: 錯誤類型

        Returns:
            錯誤描述
        """
        return self.ERROR_CATEGORIES.get(error_type, f"未知錯誤類型: {error_type}")

    def get_session_statistics(self) -> Dict[str, Any]:
        """
        獲取當前會話的錯誤統計

        Returns:
            會話錯誤統計
        """
        if not self.session_errors:
            return {
                'total_errors': 0,
                'error_types': {},
                'retryable_errors': 0,
                'non_retryable_errors': 0
            }

        error_counter = Counter(error['error_type'] for error in self.session_errors)
        retryable_count = sum(1 for error in self.session_errors
                             if self.is_retryable_error(error['error_type']))

        return {
            'total_errors': len(self.session_errors),
            'error_types': dict(error_counter),
            'retryable_errors': retryable_count,
            'non_retryable_errors': len(self.session_errors) - retryable_count,
            'recent_errors': self.session_errors[-5:] if len(self.session_errors) > 5 else self.session_errors
        }

    def get_monthly_statistics(self, year_month: Optional[str] = None) -> Dict[str, Any]:
        """
        獲取月度錯誤統計

        Args:
            year_month: 年月字串 (格式: YYYY-MM)，預設為當前月

        Returns:
            月度錯誤統計
        """
        if year_month is None:
            year_month = datetime.now().strftime('%Y-%m')

        monthly_data = self.monthly_stats.get(year_month, {})
        total_errors = sum(monthly_data.values())

        return {
            'year_month': year_month,
            'total_errors': total_errors,
            'error_types': dict(monthly_data),
            'retryable_errors': sum(count for error_type, count in monthly_data.items()
                                  if self.is_retryable_error(error_type)),
            'non_retryable_errors': sum(count for error_type, count in monthly_data.items()
                                      if not self.is_retryable_error(error_type))
        }

    def get_overall_statistics(self) -> Dict[str, Any]:
        """
        獲取總體錯誤統計

        Returns:
            總體錯誤統計
        """
        total_errors = sum(self.error_stats.values())
        retryable_count = sum(count for error_type, count in self.error_stats.items()
                             if self.is_retryable_error(error_type))

        return {
            'total_errors': total_errors,
            'error_types': dict(self.error_stats),
            'retryable_errors': retryable_count,
            'non_retryable_errors': total_errors - retryable_count,
            'monthly_breakdown': dict(self.monthly_stats)
        }

    def generate_error_report(self, include_recent: bool = True) -> str:
        """
        生成錯誤報告

        Args:
            include_recent: 是否包含最近錯誤詳情

        Returns:
            格式化的錯誤報告
        """
        session_stats = self.get_session_statistics()
        overall_stats = self.get_overall_statistics()

        report_lines = [
            "=== Phase 14 錯誤報告 ===",
            f"報告生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "### 當前會話統計",
            f"總錯誤數: {session_stats['total_errors']}",
            f"可重試錯誤: {session_stats['retryable_errors']}",
            f"不可重試錯誤: {session_stats['non_retryable_errors']}",
            ""
        ]

        # 錯誤類型分佈
        if session_stats['error_types']:
            report_lines.append("### 會話錯誤類型分佈")
            for error_type, count in session_stats['error_types'].items():
                description = self.get_error_description(error_type)
                retryable = "可重試" if self.is_retryable_error(error_type) else "不可重試"
                report_lines.append(f"- {error_type}: {count} ({description}, {retryable})")
            report_lines.append("")

        # 最近錯誤詳情
        if include_recent and session_stats.get('recent_errors'):
            report_lines.append("### 最近錯誤詳情")
            for error in session_stats['recent_errors']:
                report_lines.append(
                    f"- URL {error['url_id']}: {error['error_type']} - {error['message'][:100]}..."
                )
            report_lines.append("")

        # 總體統計
        report_lines.extend([
            "### 總體統計",
            f"累計錯誤數: {overall_stats['total_errors']}",
            f"累計可重試錯誤: {overall_stats['retryable_errors']}",
            f"累計不可重試錯誤: {overall_stats['non_retryable_errors']}",
            ""
        ])

        return '\n'.join(report_lines)

    def clear_session_errors(self):
        """清除當前會話的錯誤記錄"""
        self.session_errors.clear()
        logger.debug("Session errors cleared")

    def get_log_files(self) -> List[Path]:
        """
        獲取所有錯誤日誌檔案

        Returns:
            錯誤日誌檔案路徑列表
        """
        if not self.logs_dir.exists():
            return []

        return sorted([
            f for f in self.logs_dir.glob("*-errors.log")
            if f.is_file()
        ])

    def cleanup_old_logs(self, keep_months: int = 12):
        """
        清理舊的日誌檔案

        Args:
            keep_months: 保留的月數
        """
        try:
            current_date = datetime.now()
            log_files = self.get_log_files()

            for log_file in log_files:
                try:
                    # 從檔案名提取年月
                    filename = log_file.stem  # 移除 .log 擴展名
                    if filename.endswith('-errors'):
                        year_month_str = filename[:-7]  # 移除 '-errors'
                        file_date = datetime.strptime(year_month_str, '%Y-%m')

                        # 計算月份差異
                        months_diff = (current_date.year - file_date.year) * 12 + (current_date.month - file_date.month)

                        if months_diff > keep_months:
                            log_file.unlink()
                            logger.info(f"Removed old log file: {log_file}")

                except Exception as e:
                    logger.warning(f"Failed to process log file {log_file}: {e}")

        except Exception as e:
            logger.error(f"Failed to cleanup old logs: {e}")