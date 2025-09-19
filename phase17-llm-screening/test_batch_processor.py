#!/usr/bin/env python3
"""
Phase 17 LLM篩選模塊 - BatchProcessor 單元測試
測試批次處理器的核心功能
"""

import sys
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, MagicMock

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.models import URLRecord, ScreeningResult
from src.database_adapter import DatabaseAdapter
from src.chatgpt_screener import ChatGPTScreener
from src.batch_processor import BatchProcessor, ProcessingReport, BatchResult


def create_test_articles(count: int) -> list:
    """創建測試文章清單"""
    articles = []
    for i in range(1, count + 1):
        article = URLRecord(
            id=i,
            title=f"Test Article {i}",
            url=f"https://example.com/{i}",
            summary=f"This is a test summary for article {i}",
            published=datetime.now()
        )
        articles.append(article)
    return articles


def create_mock_screener():
    """創建模擬的 ChatGPTScreener"""
    screener = Mock(spec=ChatGPTScreener)
    screener.screen_batch.return_value = []
    screener.get_last_usage.return_value = {
        'prompt_tokens': 100,
        'completion_tokens': 50,
        'total_tokens': 150
    }
    return screener


def create_mock_db_adapter():
    """創建模擬的 DatabaseAdapter"""
    adapter = Mock(spec=DatabaseAdapter)
    adapter.get_unscreened_urls.return_value = []
    adapter.update_screening_results.return_value = True
    adapter.get_screening_breakdown.return_value = {
        'relevant': 0, 'irrelevant': 0, 'uncertain': 0
    }
    return adapter


def test_chunk_articles():
    """測試文章分組功能"""
    print("=== 測試文章分組功能 ===")

    # 創建測試環境
    db_adapter = create_mock_db_adapter()
    screener = create_mock_screener()
    batch_processor = BatchProcessor(db_adapter, screener, batch_size=3)

    # 測試案例 1: 正好分組
    articles = create_test_articles(6)
    chunks = batch_processor._chunk_articles(articles)

    if len(chunks) == 2 and len(chunks[0]) == 3 and len(chunks[1]) == 3:
        print("✅ 正好分組測試通過 (6篇 -> 2組, 每組3篇)")
    else:
        print(f"❌ 正好分組測試失敗: {len(chunks)} 組, 每組大小: {[len(c) for c in chunks]}")
        return False

    # 測試案例 2: 有零數
    articles = create_test_articles(7)
    chunks = batch_processor._chunk_articles(articles)

    if len(chunks) == 3 and len(chunks[0]) == 3 and len(chunks[1]) == 3 and len(chunks[2]) == 1:
        print("✅ 零數分組測試通過 (7篇 -> 3組: 3+3+1)")
    else:
        print(f"❌ 零數分組測試失敗: {len(chunks)} 組, 每組大小: {[len(c) for c in chunks]}")
        return False

    # 測試案例 3: 少於批次大小
    articles = create_test_articles(2)
    chunks = batch_processor._chunk_articles(articles)

    if len(chunks) == 1 and len(chunks[0]) == 2:
        print("✅ 小於批次大小測試通過 (2篇 -> 1組)")
    else:
        print(f"❌ 小於批次大小測試失敗: {len(chunks)} 組, 每組大小: {[len(c) for c in chunks]}")
        return False

    return True


def test_dry_run_processing():
    """測試乾燥運行模式"""
    print("\n=== 測試乾燥運行模式 ===")

    # 設置模擬組件
    db_adapter = create_mock_db_adapter()
    test_articles = create_test_articles(5)
    db_adapter.get_unscreened_urls.return_value = test_articles

    screener = create_mock_screener()
    batch_processor = BatchProcessor(db_adapter, screener, batch_size=3)

    # 執行乾燥運行
    try:
        report = batch_processor.process_all_unscreened(limit=None, dry_run=True)

        # 驗證乾燥運行結果
        if (report.total_processed == 5 and
            report.successful_count == 0 and
            report.total_batches == 2 and
            report.prompt_tokens == 0 and
            report.completion_tokens == 0):
            print("✅ 乾燥運行模式測試通過")
            print(f"  - 處理文章: {report.total_processed}")
            print(f"  - 預計批次: {report.total_batches}")
            return True
        else:
            print(f"❌ 乾燥運行結果不符預期: processed={report.total_processed}, batches={report.total_batches}")
            return False

    except Exception as e:
        print(f"❌ 乾燥運行測試出現異常: {e}")
        return False


def test_successful_batch_processing():
    """測試成功的批次處理"""
    print("\n=== 測試成功批次處理 ===")

    # 設置模擬組件
    db_adapter = create_mock_db_adapter()
    test_articles = create_test_articles(4)
    db_adapter.get_unscreened_urls.return_value = test_articles

    screener = create_mock_screener()

    # 模擬每個批次返回對應的結果
    def mock_screen_batch(articles):
        # 根據文章 ID 返回對應的結果
        results = []
        for article in articles:
            results.append(ScreeningResult(
                url_id=article.id,
                result="relevant" if article.id % 2 == 1 else "irrelevant",
                confidence="high",
                evaluated_at=datetime.now()
            ))
        return results

    screener.screen_batch.side_effect = mock_screen_batch

    batch_processor = BatchProcessor(db_adapter, screener, batch_size=2)

    try:
        report = batch_processor.process_all_unscreened(limit=None, dry_run=False)

        # 驗證處理結果
        if (report.total_processed == 4 and
            report.successful_count == 4 and
            report.total_batches == 2 and
            report.error_count == 0):
            print("✅ 成功批次處理測試通過")
            print(f"  - 處理文章: {report.total_processed}")
            print(f"  - 成功數量: {report.successful_count}")
            print(f"  - 總批次數: {report.total_batches}")

            # 驗證 API 調用次數
            assert screener.screen_batch.call_count == 2, f"期望調用2次，實際{screener.screen_batch.call_count}次"
            assert db_adapter.update_screening_results.call_count == 2, "應該更新數據庫2次"

            return True
        else:
            print(f"❌ 批次處理結果不符預期")
            return False

    except Exception as e:
        print(f"❌ 批次處理測試出現異常: {e}")
        return False


def test_batch_processing_with_errors():
    """測試含錯誤的批次處理"""
    print("\n=== 測試錯誤處理 ===")

    # 設置模擬組件
    db_adapter = create_mock_db_adapter()
    test_articles = create_test_articles(6)
    db_adapter.get_unscreened_urls.return_value = test_articles

    screener = create_mock_screener()

    # 模擬第一個批次成功，第二個批次失敗
    def mock_screen_batch(articles):
        if screener.screen_batch.call_count == 1:
            # 第一次調用成功
            return [
                ScreeningResult(url_id=1, result="relevant", confidence="high", evaluated_at=datetime.now()),
                ScreeningResult(url_id=2, result="irrelevant", confidence="medium", evaluated_at=datetime.now()),
                ScreeningResult(url_id=3, result="relevant", confidence="low", evaluated_at=datetime.now())
            ]
        else:
            # 第二次調用失敗
            raise Exception("API 調用失敗")

    screener.screen_batch.side_effect = mock_screen_batch

    batch_processor = BatchProcessor(db_adapter, screener, batch_size=3)

    try:
        report = batch_processor.process_all_unscreened(limit=None, dry_run=False)

        # 驗證錯誤處理結果
        if (report.total_processed == 6 and
            report.successful_count == 3 and  # 只有第一個批次成功
            report.error_count == 3 and       # 第二個批次失敗
            report.total_batches == 2):
            print("✅ 錯誤處理測試通過")
            print(f"  - 處理文章: {report.total_processed}")
            print(f"  - 成功數量: {report.successful_count}")
            print(f"  - 錯誤數量: {report.error_count}")
            return True
        else:
            print(f"❌ 錯誤處理結果不符預期")
            print(f"  processed={report.total_processed}, successful={report.successful_count}, errors={report.error_count}")
            return False

    except Exception as e:
        print(f"❌ 錯誤處理測試出現異常: {e}")
        return False


def test_empty_url_list():
    """測試空 URL 清單處理"""
    print("\n=== 測試空 URL 清單 ===")

    # 設置模擬組件
    db_adapter = create_mock_db_adapter()
    db_adapter.get_unscreened_urls.return_value = []  # 返回空清單

    screener = create_mock_screener()
    batch_processor = BatchProcessor(db_adapter, screener, batch_size=3)

    try:
        report = batch_processor.process_all_unscreened(limit=None, dry_run=False)

        # 驗證空清單處理
        if (report.total_processed == 0 and
            report.successful_count == 0 and
            report.total_batches == 0):
            print("✅ 空 URL 清單處理測試通過")

            # 確保沒有調用篩選器
            screener.screen_batch.assert_not_called()
            return True
        else:
            print(f"❌ 空清單處理結果不符預期")
            return False

    except Exception as e:
        print(f"❌ 空清單處理測試出現異常: {e}")
        return False


def test_limit_parameter():
    """測試 limit 參數功能"""
    print("\n=== 測試 limit 參數 ===")

    # 設置模擬組件
    db_adapter = create_mock_db_adapter()
    test_articles = create_test_articles(10)  # 創建10篇文章

    screener = create_mock_screener()
    batch_processor = BatchProcessor(db_adapter, screener, batch_size=3)

    try:
        # 測試 limit=5
        batch_processor.process_all_unscreened(limit=5, dry_run=True)

        # 驗證 get_unscreened_urls 被正確調用
        db_adapter.get_unscreened_urls.assert_called_with(limit=5)
        print("✅ limit 參數測試通過")
        return True

    except Exception as e:
        print(f"❌ limit 參數測試出現異常: {e}")
        return False


def main():
    """運行所有 BatchProcessor 測試"""
    print("BatchProcessor 單元測試")
    print("=" * 50)

    tests = [
        test_chunk_articles,
        test_dry_run_processing,
        test_successful_batch_processing,
        test_batch_processing_with_errors,
        test_empty_url_list,
        test_limit_parameter
    ]

    passed = 0
    total = len(tests)

    for test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ 測試 {test_func.__name__} 出現異常: {e}")

    print("\n" + "=" * 50)
    print(f"BatchProcessor 測試結果: {passed}/{total} 通過")

    if passed == total:
        print("🎉 所有 BatchProcessor 測試通過！")
        return True
    else:
        print("⚠️ 部分測試失敗，請檢查 BatchProcessor 實現")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)