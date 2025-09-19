#!/usr/bin/env python3
"""
BatchProcessor - 批次處理邏輯和進度管理
職責: 批次處理邏輯和進度管理
"""

import logging
from typing import List, Dict, Any
from datetime import datetime

from .models import URLRecord, ScreeningResult, BatchResult, ProcessingReport
from .database_adapter import DatabaseAdapter
from .chatgpt_screener import ChatGPTScreener


class BatchProcessor:
    """批次處理器 - 管理文章的批次處理邏輯"""

    def __init__(self, db_adapter: DatabaseAdapter, screener: ChatGPTScreener, batch_size: int):
        """初始化批次處理器

        Args:
            db_adapter: 數據庫適配器實例
            screener: ChatGPT篩選器實例
            batch_size: 批次大小 (從配置傳入)
        """
        self.db_adapter = db_adapter
        self.screener = screener
        self.batch_size = batch_size
        self.logger = logging.getLogger('batch_processor')

    def process_all_unscreened(self, limit: int = None, dry_run: bool = False) -> ProcessingReport:
        """處理所有未篩選的 URL

        Args:
            limit: 限制處理數量 (用於測試)
            dry_run: 乾燥運行模式，不實際調用 API

        Returns:
            ProcessingReport: 完整的處理報告
        """
        start_time = datetime.now()

        # 1. 獲取未篩選 URL 清單
        self.logger.info("獲取未篩選 URL 清單 (限制: %s)", limit or "無限制")
        unscreened_urls = self.db_adapter.get_unscreened_urls(limit=limit)

        if not unscreened_urls:
            self.logger.info("沒有待篩選的 URL")
            return ProcessingReport(
                total_processed=0, successful_count=0, error_count=0,
                relevant_count=0, irrelevant_count=0, uncertain_count=0,
                processing_time=0.0, total_batches=0,
                prompt_tokens=0, completion_tokens=0, batch_results=[]
            )

        # 2. 分批處理
        article_chunks = self._chunk_articles(unscreened_urls)
        total_batches = len(article_chunks)

        self.logger.info("將 %d 篇文章分為 %d 個批次處理 (批次大小: %d)",
                        len(unscreened_urls), total_batches, self.batch_size)

        if dry_run:
            return self._handle_dry_run(unscreened_urls, total_batches)

        # 3. 執行批次處理
        batch_results = []
        total_successful = 0
        total_errors = 0
        total_prompt_tokens = 0
        total_completion_tokens = 0

        # 累積本次處理的分類結果
        relevant_count = 0
        irrelevant_count = 0
        uncertain_count = 0

        for batch_num, batch_articles in enumerate(article_chunks, 1):
            self.logger.info("處理第 %d/%d 批次，包含 %d 篇文章",
                           batch_num, total_batches, len(batch_articles))

            batch_result = self.process_batch(batch_articles, batch_num)
            batch_results.append(batch_result)

            total_successful += batch_result.successful_count
            total_errors += batch_result.failed_count
            total_prompt_tokens += batch_result.prompt_tokens
            total_completion_tokens += batch_result.completion_tokens

            # 累積本批次的分類結果
            for result in batch_result.results:
                if result.result == 'relevant':
                    relevant_count += 1
                elif result.result == 'irrelevant':
                    irrelevant_count += 1
                elif result.result == 'uncertain':
                    uncertain_count += 1

        # 4. 生成處理報告
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()

        report = ProcessingReport(
            total_processed=len(unscreened_urls),
            successful_count=total_successful,
            error_count=total_errors,
            relevant_count=relevant_count,
            irrelevant_count=irrelevant_count,
            uncertain_count=uncertain_count,
            processing_time=processing_time,
            total_batches=total_batches,
            prompt_tokens=total_prompt_tokens,
            completion_tokens=total_completion_tokens,
            batch_results=batch_results
        )

        self._log_final_report(report)
        return report

    def process_batch(self, articles: List[URLRecord], batch_number: int) -> BatchResult:
        """處理單個批次

        Args:
            articles: 要處理的文章清單
            batch_number: 批次編號

        Returns:
            BatchResult: 批次處理結果
        """
        start_time = datetime.now()

        try:
            # 調用 ChatGPT 進行篩選
            screening_results = self.screener.screen_batch(articles)

            # 獲取 token 使用量
            last_usage = self.screener.get_last_usage()
            prompt_tokens = last_usage.get('prompt_tokens', 0)
            completion_tokens = last_usage.get('completion_tokens', 0)

            if screening_results:
                # 將結果寫回數據庫
                success = self.db_adapter.update_screening_results(screening_results)

                if success:
                    successful_count = len(screening_results)
                    self.logger.info("第 %d 批次處理成功，篩選 %d 篇文章",
                                   batch_number, successful_count)
                else:
                    successful_count = 0
                    screening_results = []  # 資料庫更新失敗，清空結果
                    self.logger.error("第 %d 批次資料庫更新失敗", batch_number)
            else:
                successful_count = 0
                screening_results = []
                self.logger.warning("第 %d 批次沒有獲得篩選結果", batch_number)

            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()

            return BatchResult(
                batch_number=batch_number,
                articles_count=len(articles),
                successful_count=successful_count,
                failed_count=len(articles) - successful_count,
                processing_time=processing_time,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                results=screening_results or []
            )

        except Exception as e:
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()

            self.logger.error("第 %d 批次處理失敗: %s", batch_number, e)

            return BatchResult(
                batch_number=batch_number,
                articles_count=len(articles),
                successful_count=0,
                failed_count=len(articles),
                processing_time=processing_time,
                prompt_tokens=0,
                completion_tokens=0,
                results=[],
                error_message=str(e)
            )

    def _chunk_articles(self, articles: List[URLRecord]) -> List[List[URLRecord]]:
        """將文章分組為批次 (使用 self.batch_size)

        Args:
            articles: 文章清單

        Returns:
            List[List[URLRecord]]: 分組後的文章批次
        """
        chunks = []
        for i in range(0, len(articles), self.batch_size):
            chunk = articles[i:i + self.batch_size]
            chunks.append(chunk)
        return chunks

    def _handle_dry_run(self, articles: List[URLRecord], total_batches: int) -> ProcessingReport:
        """處理乾燥運行模式

        Args:
            articles: 文章清單
            total_batches: 預計批次數量

        Returns:
            ProcessingReport: 乾燥運行報告
        """
        self.logger.info("乾燥運行模式: 跳過實際 LLM 調用")
        self.logger.info("預計處理 %d 筆 URL，預計批次數量: %d", len(articles), total_batches)

        # 顯示幾個樣本
        sample_size = min(3, len(articles))
        self.logger.info("樣本文章:")
        for i, article in enumerate(articles[:sample_size]):
            self.logger.info("  [%d] %s", article.id,
                           article.title[:60] + ("..." if len(article.title) > 60 else ""))

        return ProcessingReport(
            total_processed=len(articles),
            successful_count=0,
            error_count=0,
            relevant_count=0,
            irrelevant_count=0,
            uncertain_count=0,
            processing_time=0.0,
            total_batches=total_batches,
            prompt_tokens=0,
            completion_tokens=0,
            batch_results=[]
        )


    def _log_final_report(self, report: ProcessingReport):
        """記錄最終處理報告"""
        self.logger.info("=== 批次處理完成 ===")
        self.logger.info("總計處理: %d 篇文章", report.total_processed)
        self.logger.info("成功篩選: %d 篇文章", report.successful_count)
        self.logger.info("失敗數量: %d 篇文章", report.error_count)
        self.logger.info("處理批次: %d 批次", report.total_batches)
        self.logger.info("總處理時間: %.2f 秒", report.processing_time)

        if report.prompt_tokens > 0 or report.completion_tokens > 0:
            self.logger.info("Token 使用量: prompt=%d, completion=%d, 總計=%d",
                           report.prompt_tokens, report.completion_tokens,
                           report.prompt_tokens + report.completion_tokens)

        if report.successful_count > 0:
            self.logger.info("篩選結果分布:")
            self.logger.info("  - 相關 (relevant): %d", report.relevant_count)
            self.logger.info("  - 不相關 (irrelevant): %d", report.irrelevant_count)
            self.logger.info("  - 不確定 (uncertain): %d", report.uncertain_count)