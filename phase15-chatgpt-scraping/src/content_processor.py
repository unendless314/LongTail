"""
Phase 14 Content Processor
核心內容處理邏輯，整合 Gemini API 和檔案輸出
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Dict, Any, Optional

from chatgpt_client import ChatGPTClient, ContentResult
from url_loader import URLRecord
from error_logger import ErrorLogger
from utils import (
    get_safe_output_path,
    safe_write_file,
    validate_markdown_content,
    ensure_directory,
    extract_file_info
)

logger = logging.getLogger(__name__)


class ContentProcessor:
    """
    內容處理器
    負責整合 Gemini API 調用和檔案輸出的完整流程
    """

    def __init__(self, api_client: ChatGPTClient, output_config: Dict[str, Any],
                 processing_config: Dict[str, Any], error_logger: Optional[ErrorLogger] = None):
        """
        初始化內容處理器

        Args:
            api_client: 已配置的 ChatGPT API 客戶端
            output_config: 輸出配置 (包含路徑、格式等設定)
            processing_config: 處理配置 (包含品質要求等設定)
            error_logger: 錯誤日誌記錄器 (可選)
        """
        self.api_client = api_client
        self.output_config = output_config
        self.processing_config = processing_config
        self.error_logger = error_logger

        # 提取輸出配置
        self.output_dir = Path(output_config.get('markdown_dir', 'data/output/markdown'))
        self.skip_existing = output_config.get('skip_existing', True)
        self.filename_template = output_config.get('filename_template', '{url_id}_{title}')

        # 提取處理配置
        self.min_content_length = processing_config.get('min_content_length', 100)

        # 確保輸出目錄存在
        ensure_directory(self.output_dir)

        # 處理統計
        self.stats = {
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'total_time': 0.0,
            'api_calls': 0
        }

        logger.info(f"ContentProcessor initialized: output_dir={self.output_dir}, min_content_length={self.min_content_length}")

    def _parse_error_type(self, error_message: str) -> str:
        """
        從錯誤訊息中解析錯誤類型

        Args:
            error_message: 錯誤訊息字串

        Returns:
            錯誤類型標識符
        """
        if not error_message:
            return 'UNEXPECTED_ERROR'

        # 從 error_message 前綴提取錯誤類型
        error_message_upper = error_message.upper()

        # ChatGPT 返回的內容抓取錯誤（優先檢查，避免誤判）
        if error_message.strip().startswith('ERROR:'):
            # ChatGPT 按照 system prompt 返回的標準錯誤格式
            # 表示無法抓取網頁內容（動態渲染、訪問限制等）
            return 'URL_INACCESSIBLE'

        # API 相關錯誤
        if 'RATE_LIMIT' in error_message_upper:
            return 'API_RATE_LIMIT'
        elif 'TIMEOUT' in error_message_upper:
            return 'API_TIMEOUT'
        elif 'AUTH' in error_message_upper:
            return 'API_AUTH_ERROR'
        elif 'SERVER_ERROR' in error_message_upper:
            return 'API_SERVER_ERROR'
        elif 'NETWORK' in error_message_upper:
            return 'API_NETWORK_ERROR'

        # 內容相關錯誤
        elif 'INVALID_RESPONSE' in error_message_upper:
            return 'INVALID_RESPONSE'
        elif 'YAML' in error_message_upper or 'FRONTMATTER' in error_message_upper:
            return 'YAML_PARSE_ERROR'
        elif 'TOO SHORT' in error_message_upper or 'CONTENT_TOO_SHORT' in error_message_upper:
            return 'CONTENT_TOO_SHORT'
        elif 'QUALITY' in error_message_upper:
            return 'CONTENT_QUALITY_LOW'

        # URL 相關錯誤
        elif 'INACCESSIBLE' in error_message_upper or '404' in error_message_upper:
            return 'URL_INACCESSIBLE'
        elif 'UNSUPPORTED' in error_message_upper:
            return 'UNSUPPORTED_FILE_TYPE'

        # 檔案相關錯誤
        elif 'WRITE' in error_message_upper or 'SAVE' in error_message_upper:
            return 'FILE_WRITE_ERROR'
        elif 'PERMISSION' in error_message_upper:
            return 'FILE_PERMISSION_ERROR'

        # 處理流程錯誤
        elif 'VALIDATION' in error_message_upper:
            return 'CONTENT_QUALITY_LOW'
        elif 'PROCESSING' in error_message_upper:
            return 'PROCESSING_FAILED'

        # 預設為未預期錯誤
        return 'UNEXPECTED_ERROR'

    def _log_error(self, url_record: URLRecord, error_type: str,
                  error_message: str, additional_data: Optional[Dict] = None):
        """
        記錄錯誤到 ErrorLogger

        Args:
            url_record: URL 記錄
            error_type: 錯誤類型
            error_message: 錯誤訊息
            additional_data: 額外資料
        """
        if self.error_logger:
            self.error_logger.log_error(
                url_id=url_record.id,
                error_type=error_type,
                url=url_record.url,
                message=error_message,
                additional_data=additional_data
            )

    async def process_url(self, url_record: URLRecord) -> ContentResult:
        """
        處理單一 URL 記錄

        Args:
            url_record: 待處理的 URL 記錄

        Returns:
            ContentResult: 處理結果
        """
        start_time = time.time()
        self.stats['processed'] += 1

        try:
            logger.info(f"Processing URL {url_record.id}: {url_record.title[:50]}...")

            # 檢查是否應該跳過已存在的檔案
            output_path = self._get_output_path(url_record)
            if self.skip_existing and output_path.exists():
                logger.info(f"Skipping existing file: {output_path.name}")
                self.stats['skipped'] += 1
                return ContentResult(
                    url_id=url_record.id,
                    success=True,
                    content=f"Skipped: File already exists at {output_path}",
                    error_message=None
                )

            # 調用 Gemini API 進行內容抓取
            self.stats['api_calls'] += 1
            api_result = await self.api_client.extract_content(url_record)

            # 檢查 API 調用結果
            if not api_result.success:
                logger.error(f"API extraction failed for URL {url_record.id}: {api_result.error_message}")
                error_type = self._parse_error_type(api_result.error_message)
                self._log_error(url_record, error_type, api_result.error_message)
                self.stats['failed'] += 1
                return api_result

            # 驗證內容品質
            is_valid, validation_message = validate_markdown_content(api_result.content, self.min_content_length)
            if not is_valid:
                error_msg = f"Content validation failed: {validation_message}"
                logger.warning(f"URL {url_record.id} - {error_msg}")
                error_type = self._parse_error_type(error_msg)
                self._log_error(url_record, error_type, error_msg)
                self.stats['failed'] += 1
                return ContentResult(
                    url_id=url_record.id,
                    success=False,
                    content="",
                    error_message=error_msg
                )

            # 保存 Markdown 檔案
            save_success = self._save_markdown(url_record, api_result.content)
            if not save_success:
                error_msg = "Failed to save markdown file"
                logger.error(f"URL {url_record.id} - {error_msg}")
                error_type = self._parse_error_type(error_msg)
                self._log_error(url_record, error_type, error_msg)
                self.stats['failed'] += 1
                return ContentResult(
                    url_id=url_record.id,
                    success=False,
                    content=api_result.content,
                    error_message=error_msg
                )

            # 成功處理
            processing_time = time.time() - start_time
            self.stats['successful'] += 1
            self.stats['total_time'] += processing_time

            logger.info(f"Successfully processed URL {url_record.id} in {processing_time:.2f}s")
            return ContentResult(
                url_id=url_record.id,
                success=True,
                content=api_result.content,
                error_message=None
            )

        except Exception as e:
            processing_time = time.time() - start_time
            self.stats['failed'] += 1
            self.stats['total_time'] += processing_time

            error_msg = f"Unexpected error: {str(e)}"
            logger.error(f"URL {url_record.id} - {error_msg}", exc_info=True)

            error_type = self._parse_error_type(error_msg)
            self._log_error(url_record, error_type, error_msg, {
                'exception_type': type(e).__name__,
                'processing_time': processing_time
            })

            return ContentResult(
                url_id=url_record.id,
                success=False,
                content="",
                error_message=error_msg
            )

    def _get_output_path(self, url_record: URLRecord) -> Path:
        """
        生成輸出檔案路徑

        Args:
            url_record: URL 記錄

        Returns:
            Path: 完整的輸出檔案路徑
        """
        return get_safe_output_path(
            base_dir=str(self.output_dir),
            url_id=url_record.id,
            title=url_record.title,
            template=self.filename_template
        )

    def _save_markdown(self, url_record: URLRecord, content: str) -> bool:
        """
        保存 Markdown 檔案

        Args:
            url_record: URL 記錄
            content: Markdown 內容（包含 YAML frontmatter）

        Returns:
            bool: 保存是否成功
        """
        try:
            output_path = self._get_output_path(url_record)

            # 使用安全寫入方法
            success = safe_write_file(output_path, content)

            if success:
                # 記錄檔案資訊
                file_info = extract_file_info(output_path)
                logger.debug(f"Saved file: {output_path.name} ({file_info.get('size_bytes', 0)} bytes)")
                return True
            else:
                logger.error(f"Failed to write file: {output_path}")
                return False

        except Exception as e:
            logger.error(f"Error saving markdown for URL {url_record.id}: {e}")
            return False

    async def process_batch(self, url_records: list[URLRecord],
                          progress_callback: Optional[callable] = None) -> Dict[str, Any]:
        """
        批量處理 URL 記錄

        Args:
            url_records: URL 記錄列表
            progress_callback: 進度回調函數 (可選)

        Returns:
            Dict: 批量處理結果統計
        """
        total_count = len(url_records)
        logger.info(f"Starting batch processing of {total_count} URLs")

        # 重置統計
        self.stats = {
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'total_time': 0.0,
            'api_calls': 0
        }

        batch_start_time = time.time()
        results = []

        for i, url_record in enumerate(url_records, 1):
            try:
                # 處理單一 URL
                result = await self.process_url(url_record)
                results.append(result)

                # 調用進度回調
                if progress_callback:
                    progress_callback(i, total_count, result)

                # 進度輸出由 progress_callback 處理，這裡不重複輸出

            except Exception as e:
                logger.error(f"Batch processing error for URL {url_record.id}: {e}")
                error_msg = f"Batch processing error: {str(e)}"
                error_type = self._parse_error_type(error_msg)
                self._log_error(url_record, error_type, error_msg, {
                    'batch_index': i,
                    'exception_type': type(e).__name__
                })
                results.append(ContentResult(
                    url_id=url_record.id,
                    success=False,
                    content="",
                    error_message=error_msg
                ))

        # 計算最終統計
        batch_time = time.time() - batch_start_time
        success_rate = (self.stats['successful'] / total_count * 100) if total_count > 0 else 0
        avg_time = self.stats['total_time'] / self.stats['processed'] if self.stats['processed'] > 0 else 0

        final_stats = {
            'total_urls': total_count,
            'successful': self.stats['successful'],
            'failed': self.stats['failed'],
            'skipped': self.stats['skipped'],
            'success_rate': success_rate,
            'total_batch_time': batch_time,
            'avg_processing_time': avg_time,
            'api_calls': self.stats['api_calls'],
            'results': results
        }

        logger.info(f"Batch processing completed: {self.stats['successful']}/{total_count} successful "
                   f"({success_rate:.1f}% success rate)")

        return final_stats

    def get_statistics(self) -> Dict[str, Any]:
        """
        獲取處理統計資訊

        Returns:
            Dict: 統計資訊
        """
        return self.stats.copy()

    def reset_statistics(self):
        """重置統計資訊"""
        self.stats = {
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'total_time': 0.0,
            'api_calls': 0
        }
        logger.debug("Statistics reset")