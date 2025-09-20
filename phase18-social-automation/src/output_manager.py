"""
輸出管理器

負責處理所有結果檔案的輸出，包括：
- 結構化目錄管理
- 檔案內容格式化
- 批量結果保存
- 輸出路徑管理
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from .config_manager import ConfigManager
from .data_models import ProcessResult
from .exceptions import OutputError


logger = logging.getLogger(__name__)


class OutputManager:
    """檔案輸出管理器

    管理所有處理結果的檔案輸出，包括：
    - 按 API 提供者分離的目錄結構
    - 統一的檔案內容格式
    - 批量處理結果的組織
    """

    def __init__(self, config_manager: ConfigManager):
        """初始化輸出管理器

        Args:
            config_manager: 配置管理器實例

        Raises:
            OutputError: 輸出配置錯誤或目錄創建失敗
        """
        self.config_manager = config_manager
        self.output_config = config_manager.get_output_config()
        self.api_config = config_manager.get_api_config()

        # 解析輸出配置
        self.base_path = Path(self.output_config['base_path'])
        self.file_format = self.output_config['file_format']

        # 創建輸出目錄結構
        self._ensure_directories()

        logger.info(f"Output Manager initialized - Base path: {self.base_path}")

    def _ensure_directories(self) -> None:
        """確保輸出目錄結構存在"""
        try:
            # 創建基礎輸出目錄
            self.base_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Created base output directory: {self.base_path}")

            # 為每個啟用的 API 提供者創建子目錄
            enabled_apis = self.config_manager.get_enabled_apis()
            for provider_name in enabled_apis:
                provider_dir = self.base_path / provider_name
                provider_dir.mkdir(exist_ok=True)
                logger.debug(f"Created provider directory: {provider_dir}")

            logger.info(f"Output directories ready for {len(enabled_apis)} providers")

        except Exception as e:
            error_msg = f"Failed to create output directories: {e}"
            logger.error(error_msg)
            raise OutputError(error_msg, file_path=str(self.base_path), operation="directory_creation")

    def save_result(self, result: ProcessResult) -> str:
        """儲存單一處理結果到檔案

        Args:
            result: 處理結果

        Returns:
            str: 保存的檔案路徑

        Raises:
            OutputError: 檔案保存失敗
        """
        try:
            # 生成檔案路徑
            file_path = self._get_file_path(result)

            # 更新結果中的檔案路徑（在格式化內容之前）
            result.file_path = str(file_path)

            # 格式化內容
            content = self._format_content(result)

            # 確保目錄存在
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # 寫入檔案
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            logger.debug(f"Result saved to: {file_path}")
            return str(file_path)

        except Exception as e:
            error_msg = f"Failed to save result: {e}"
            logger.error(f"{error_msg} - Article: {result.article_id}, Platform: {result.platform}, Provider: {result.provider}")
            raise OutputError(error_msg, file_path=str(file_path) if 'file_path' in locals() else None, operation="file_write")

    def save_batch_results(self, batch_results: Dict[str, List[ProcessResult]]) -> Dict[str, List[str]]:
        """批量保存處理結果

        Args:
            batch_results: 以文章 ID 為 key 的結果字典

        Returns:
            Dict[str, List[str]]: 以文章 ID 為 key 的保存路徑列表

        Raises:
            OutputError: 批量保存失敗
        """
        logger.info(f"Starting batch save - {len(batch_results)} articles")

        saved_paths = {}
        total_files = 0
        failed_files = 0

        for article_id, results in batch_results.items():
            logger.debug(f"Saving results for article: {article_id}")

            article_paths = []
            for result in results:
                try:
                    file_path = self.save_result(result)
                    article_paths.append(file_path)
                    total_files += 1
                except Exception as e:
                    logger.error(f"Failed to save result for {article_id}/{result.platform}/{result.provider}: {e}")
                    failed_files += 1
                    continue

            saved_paths[article_id] = article_paths

        if failed_files > 0:
            logger.warning(f"Batch save completed with {failed_files} failures out of {total_files + failed_files} total files")
        else:
            logger.info(f"Batch save completed successfully - {total_files} files saved")

        return saved_paths

    def _get_file_path(self, result: ProcessResult) -> Path:
        """生成完整檔案路徑

        Args:
            result: 處理結果

        Returns:
            Path: 完整檔案路徑
        """
        # 格式化檔名：使用配置中的格式模板
        filename = self.file_format.format(
            article_id=result.article_id,
            platform=result.platform
        )

        # 組成完整路徑：base_path/provider/filename
        file_path = self.base_path / result.provider / filename

        return file_path

    def _format_content(self, result: ProcessResult) -> str:
        """格式化輸出內容

        Args:
            result: 處理結果

        Returns:
            str: 格式化的檔案內容
        """
        # 格式化時間戳
        timestamp_str = result.timestamp.strftime("%Y-%m-%d %H:%M:%S")

        # 構建檔案頭部資訊
        header = f"""# 社群內容生成結果

## 生成資訊
- **文章 ID**: {result.article_id}
- **目標平台**: {result.platform}
- **生成模型**: {result.provider}
- **生成時間**: {timestamp_str}
- **處理時間**: {result.processing_time:.2f}秒

## Token 使用統計
- **輸入 Token**: {result.token_usage.input_tokens:,}
- **輸出 Token**: {result.token_usage.output_tokens:,}
- **總計 Token**: {result.token_usage.total_tokens:,}

---

## 生成內容

{result.content}

---

> 本內容由 Phase 18 社群自動化系統生成
> 生成檔案: {Path(result.file_path).name if result.file_path else "未指定"}
"""

        return header

    def create_summary_report(self, batch_results: Dict[str, List[ProcessResult]]) -> str:
        """創建批量處理摘要報告

        Args:
            batch_results: 批量處理結果

        Returns:
            str: 摘要報告檔案路徑
        """
        try:
            # 統計資料
            total_articles = len(batch_results)
            total_results = sum(len(results) for results in batch_results.values())

            # 按提供者統計
            provider_stats = {}
            platform_stats = {}
            total_tokens = {"input": 0, "output": 0}

            for article_id, results in batch_results.items():
                for result in results:
                    # 提供者統計
                    if result.provider not in provider_stats:
                        provider_stats[result.provider] = {"count": 0, "tokens": 0}
                    provider_stats[result.provider]["count"] += 1
                    provider_stats[result.provider]["tokens"] += result.token_usage.total_tokens

                    # 平台統計
                    if result.platform not in platform_stats:
                        platform_stats[result.platform] = 0
                    platform_stats[result.platform] += 1

                    # 總 Token 統計
                    total_tokens["input"] += result.token_usage.input_tokens
                    total_tokens["output"] += result.token_usage.output_tokens

            # 生成報告內容
            report_content = f"""# 批量處理摘要報告

## 處理概況
- **處理時間**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **文章總數**: {total_articles}
- **生成結果總數**: {total_results}
- **平均每篇文章結果數**: {total_results/total_articles:.1f}

## API 提供者統計
"""

            for provider, stats in provider_stats.items():
                report_content += f"- **{provider}**: {stats['count']} 個結果，{stats['tokens']:,} tokens\n"

            report_content += f"\n## 平台統計\n"

            for platform, count in platform_stats.items():
                report_content += f"- **{platform}**: {count} 個結果\n"

            report_content += f"""
## Token 使用總計
- **輸入 Token**: {total_tokens['input']:,}
- **輸出 Token**: {total_tokens['output']:,}
- **總計 Token**: {total_tokens['input'] + total_tokens['output']:,}

## 詳細結果
"""

            for article_id, results in batch_results.items():
                report_content += f"\n### 文章 {article_id}\n"
                for result in results:
                    report_content += f"- {result.platform} ({result.provider}): {result.token_usage.total_tokens:,} tokens\n"

            # 保存報告檔案
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_filename = f"batch_summary_{timestamp}.md"
            report_path = self.base_path / report_filename

            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)

            logger.info(f"Summary report created: {report_path}")
            return str(report_path)

        except Exception as e:
            error_msg = f"Failed to create summary report: {e}"
            logger.error(error_msg)
            raise OutputError(error_msg, operation="report_creation")

    def cleanup_old_files(self, days_to_keep: int = 30) -> int:
        """清理舊的輸出檔案

        Args:
            days_to_keep: 保留天數

        Returns:
            int: 清理的檔案數量
        """
        try:
            cutoff_time = datetime.now().timestamp() - (days_to_keep * 24 * 3600)
            deleted_count = 0

            for file_path in self.base_path.rglob("*.md"):
                if file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    deleted_count += 1
                    logger.debug(f"Deleted old file: {file_path}")

            logger.info(f"Cleanup completed - {deleted_count} files deleted")
            return deleted_count

        except Exception as e:
            error_msg = f"Failed to cleanup old files: {e}"
            logger.error(error_msg)
            raise OutputError(error_msg, operation="cleanup")

    def get_output_summary(self) -> Dict[str, Any]:
        """取得輸出管理器摘要資訊"""
        try:
            # 統計各目錄的檔案數量
            directory_stats = {}
            total_files = 0

            for provider_dir in self.base_path.iterdir():
                if provider_dir.is_dir():
                    file_count = len(list(provider_dir.glob("*.md")))
                    directory_stats[provider_dir.name] = file_count
                    total_files += file_count

            return {
                "base_path": str(self.base_path),
                "file_format": self.file_format,
                "total_files": total_files,
                "directory_stats": directory_stats,
                "directories_ready": list(directory_stats.keys())
            }

        except Exception as e:
            logger.error(f"Failed to get output summary: {e}")
            return {"error": str(e)}