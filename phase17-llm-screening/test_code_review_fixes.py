#!/usr/bin/env python3
"""
Phase 17 - Code Review 修復驗證測試
驗證所有 Code Review 問題都已正確修復
"""

import sys
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.models import URLRecord, ScreeningResult
from src.database_adapter import DatabaseAdapter
from src.chatgpt_screener import ChatGPTScreener
from src.batch_processor import BatchProcessor


def test_processing_report_counts_accuracy():
    """測試處理報告計數準確性 - 應基於本次批次結果，而非整個資料庫統計"""
    print("=== 測試處理報告計數準確性 ===")

    # 創建模擬組件
    db_adapter = Mock(spec=DatabaseAdapter)
    test_articles = [
        URLRecord(id=1, title="Test 1", url="http://test1.com", summary="Summary 1", published=datetime.now()),
        URLRecord(id=2, title="Test 2", url="http://test2.com", summary="Summary 2", published=datetime.now()),
        URLRecord(id=3, title="Test 3", url="http://test3.com", summary="Summary 3", published=datetime.now())
    ]
    db_adapter.get_unscreened_urls.return_value = test_articles

    screener = Mock(spec=ChatGPTScreener)

    # 模擬篩選結果 - 1個相關，1個不相關，1個不確定
    mock_results = [
        ScreeningResult(url_id=1, result="relevant", confidence="high", evaluated_at=datetime.now()),
        ScreeningResult(url_id=2, result="irrelevant", confidence="medium", evaluated_at=datetime.now()),
        ScreeningResult(url_id=3, result="uncertain", confidence="low", evaluated_at=datetime.now())
    ]
    screener.screen_batch.return_value = mock_results
    screener.get_last_usage.return_value = {'prompt_tokens': 100, 'completion_tokens': 50, 'total_tokens': 150}

    db_adapter.update_screening_results.return_value = True

    # 不模擬 get_screening_breakdown，因為新邏輯不應該調用它
    batch_processor = BatchProcessor(db_adapter, screener, batch_size=50)

    try:
        # 執行處理
        report = batch_processor.process_all_unscreened(limit=None, dry_run=False)

        # 驗證計數基於實際批次結果
        expected_relevant = 1
        expected_irrelevant = 1
        expected_uncertain = 1

        if (report.relevant_count == expected_relevant and
            report.irrelevant_count == expected_irrelevant and
            report.uncertain_count == expected_uncertain):
            print("✅ 處理報告計數準確性測試通過")
            print(f"  - 相關: {report.relevant_count} (期望: {expected_relevant})")
            print(f"  - 不相關: {report.irrelevant_count} (期望: {expected_irrelevant})")
            print(f"  - 不確定: {report.uncertain_count} (期望: {expected_uncertain})")
            return True
        else:
            print("❌ 處理報告計數不正確")
            print(f"  - 相關: {report.relevant_count} (期望: {expected_relevant})")
            print(f"  - 不相關: {report.irrelevant_count} (期望: {expected_irrelevant})")
            print(f"  - 不確定: {report.uncertain_count} (期望: {expected_uncertain})")
            return False

    except Exception as e:
        print(f"❌ 處理報告計數測試失敗: {e}")
        return False


def test_limit_zero_handling():
    """測試 --limit 0 正確處理"""
    print("\n=== 測試 --limit 0 處理 ===")

    # 創建臨時資料庫
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        # 創建測試資料庫
        conn = sqlite3.connect(db_path)
        conn.execute("""
            CREATE TABLE urls (
                id INTEGER PRIMARY KEY,
                title TEXT,
                url TEXT,
                summary TEXT,
                published TEXT,
                result TEXT
            )
        """)
        # 插入一些測試資料
        for i in range(5):
            conn.execute(
                "INSERT INTO urls (id, title, url, summary, published) VALUES (?, ?, ?, ?, ?)",
                (i+1, f"Test {i+1}", f"http://test{i+1}.com", f"Summary {i+1}", datetime.now().isoformat())
            )
        conn.commit()
        conn.close()

        # 測試 limit=0
        db_adapter = DatabaseAdapter(str(db_path))
        result_0 = db_adapter.get_unscreened_urls(limit=0)

        # 測試 limit=2
        result_2 = db_adapter.get_unscreened_urls(limit=2)

        # 測試 limit=None
        result_none = db_adapter.get_unscreened_urls(limit=None)

        if (len(result_0) == 0 and
            len(result_2) == 2 and
            len(result_none) == 5):
            print("✅ --limit 0 處理測試通過")
            print(f"  - limit=0: {len(result_0)} 筆 (期望: 0)")
            print(f"  - limit=2: {len(result_2)} 筆 (期望: 2)")
            print(f"  - limit=None: {len(result_none)} 筆 (期望: 5)")
            return True
        else:
            print("❌ --limit 0 處理測試失敗")
            print(f"  - limit=0: {len(result_0)} 筆 (期望: 0)")
            print(f"  - limit=2: {len(result_2)} 筆 (期望: 2)")
            print(f"  - limit=None: {len(result_none)} 筆 (期望: 5)")
            return False

    finally:
        if db_path.exists():
            db_path.unlink()


def test_dataclass_unification():
    """測試資料模型統一性"""
    print("\n=== 測試資料模型統一性 ===")

    try:
        # 驗證可以正確導入統一的模型
        from src.models import BatchResult, ProcessingReport
        from src.batch_processor import BatchProcessor

        # 檢查 BatchProcessor 使用的是正確的模型
        import inspect
        batch_processor_source = inspect.getsource(BatchProcessor)

        # 確認沒有重複定義
        if ("class BatchResult:" not in batch_processor_source and
            "class ProcessingReport:" not in batch_processor_source):
            print("✅ 資料模型統一性測試通過")
            print("  - BatchProcessor 不再包含重複的 dataclass 定義")
            print("  - 統一使用 models.py 中的定義")

            # 驗證模型結構包含所有必要欄位
            batch_result_fields = set(BatchResult.__dataclass_fields__.keys())
            expected_fields = {'batch_number', 'articles_count', 'successful_count',
                             'failed_count', 'processing_time', 'prompt_tokens',
                             'completion_tokens', 'results', 'error_message'}

            if expected_fields.issubset(batch_result_fields):
                print("  - BatchResult 包含所有必要欄位")
                return True
            else:
                missing = expected_fields - batch_result_fields
                print(f"❌ BatchResult 缺少欄位: {missing}")
                return False
        else:
            print("❌ 資料模型統一性測試失敗")
            print("  - BatchProcessor 仍包含重複的 dataclass 定義")
            return False

    except Exception as e:
        print(f"❌ 資料模型統一性測試失敗: {e}")
        return False


def main():
    """運行所有 Code Review 修復驗證測試"""
    print("Code Review 修復驗證測試")
    print("=" * 50)

    tests = [
        test_processing_report_counts_accuracy,
        test_limit_zero_handling,
        test_dataclass_unification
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
    print(f"Code Review 修復驗證結果: {passed}/{total} 通過")

    if passed == total:
        print("🎉 所有 Code Review 問題都已正確修復！")
        print("\n📋 修復摘要:")
        print("  ✅ High - 處理報告計數失真 → 已修復")
        print("  ✅ Medium - --limit 0 處理邏輯 → 已修復")
        print("  ✅ Medium - 資料類型重複定義 → 已修復")
        return True
    else:
        print(f"⚠️ 仍有 {total - passed} 個問題未完全修復")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)