#!/usr/bin/env python3
"""
Phase 17 LLM篩選模塊 - 核心組件單元測試
測試 DatabaseAdapter 和 ChatGPTScreener 的關鍵功能
"""

import sys
import json
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.models import URLRecord, ScreeningResult
from src.database_adapter import DatabaseAdapter
from src.chatgpt_screener import ChatGPTScreener


def test_prompt_building():
    """測試 ChatGPT prompt 構建功能"""
    print("=== 測試 Prompt 構建功能 ===")

    # 創建測試文章
    test_articles = [
        URLRecord(
            id=1,
            title="New DeFi Protocol Launches on Ethereum",
            url="https://example.com/defi-protocol",
            summary="A revolutionary new DeFi protocol has launched on Ethereum, offering yield farming opportunities.",
            published=datetime.now()
        ),
        URLRecord(
            id=2,
            title="Bitcoin Price Analysis for 2024",
            url="https://example.com/btc-analysis",
            summary="Technical analysis suggests Bitcoin may reach new highs in 2024 based on market indicators.",
            published=datetime.now()
        )
    ]

    # 創建測試配置
    test_config = {
        'api_key': 'test-key',
        'model': 'gpt-5-mini',
        'max_completion_tokens': 8000,
        'temperature': 1.0,
        'timeout': 120,
        'max_retries': 3,
        'system_prompt': 'Test system prompt',
        'user_template': '{articles}'
    }

    # 初始化 screener
    screener = ChatGPTScreener(test_config)

    # 測試 prompt 構建
    try:
        user_prompt = screener._build_batch_prompt(test_articles)
        print("✅ Prompt 構建成功")
        print(f"生成的 prompt 長度: {len(user_prompt)} 字符")
        print("Prompt 內容預覽:")
        print(user_prompt[:300] + "..." if len(user_prompt) > 300 else user_prompt)
        return True
    except Exception as e:
        print(f"❌ Prompt 構建失敗: {e}")
        return False


def test_response_parsing():
    """測試 API 響應解析功能"""
    print("\n=== 測試響應解析功能 ===")

    # 創建測試文章
    test_articles = [
        URLRecord(
            id=1,
            title="Test Article 1",
            url="https://example.com/1",
            summary="Test summary 1",
            published=datetime.now()
        ),
        URLRecord(
            id=2,
            title="Test Article 2",
            url="https://example.com/2",
            summary="Test summary 2",
            published=datetime.now()
        )
    ]

    # 創建測試配置
    test_config = {
        'api_key': 'test-key',
        'model': 'gpt-5-mini',
        'max_completion_tokens': 8000,
        'temperature': 1.0,
        'timeout': 120,
        'max_retries': 3,
        'system_prompt': 'Test system prompt',
        'user_template': '{articles}'
    }

    screener = ChatGPTScreener(test_config)

    # 測試正確的 JSON 響應
    valid_response = json.dumps([
        {"id": 1, "result": "relevant", "confidence": "high"},
        {"id": 2, "result": "irrelevant", "confidence": "medium"}
    ])

    try:
        results = screener._parse_api_response(valid_response, test_articles)
        print("✅ 正確響應解析成功")
        print(f"解析出 {len(results)} 個結果")
        for result in results:
            print(f"  ID {result.url_id}: {result.result} ({result.confidence})")
    except Exception as e:
        print(f"❌ 正確響應解析失敗: {e}")
        return False

    # 測試錯誤的 JSON 響應
    print("\n測試錯誤響應處理:")

    # 測試無效 JSON
    try:
        screener._parse_api_response("invalid json", test_articles)
        print("❌ 應該拋出 JSON 錯誤")
        return False
    except ValueError as e:
        print("✅ 正確捕獲 JSON 錯誤:", str(e)[:50])

    # 測試缺少欄位的響應
    try:
        invalid_response = json.dumps([{"id": 1, "result": "relevant"}])  # 缺少 confidence
        screener._parse_api_response(invalid_response, test_articles)
        print("✅ 正確處理缺少欄位的響應")
    except Exception as e:
        print(f"⚠️ 缺少欄位響應處理: {e}")

    # 測試無效結果值
    try:
        invalid_response = json.dumps([{"id": 1, "result": "invalid_result", "confidence": "high"}])
        results = screener._parse_api_response(invalid_response, test_articles)
        print(f"✅ 正確處理無效結果值，過濾後剩餘 {len(results)} 個結果")
    except Exception as e:
        print(f"⚠️ 無效結果值處理: {e}")

    return True


def test_error_classification():
    """測試錯誤分類功能"""
    print("\n=== 測試錯誤分類功能 ===")

    test_config = {
        'api_key': 'test-key',
        'model': 'gpt-5-mini',
        'max_completion_tokens': 8000,
        'temperature': 1.0,
        'timeout': 120,
        'max_retries': 3,
        'system_prompt': 'Test system prompt',
        'user_template': '{articles}'
    }

    screener = ChatGPTScreener(test_config)

    # 測試不同錯誤類型
    test_errors = [
        ("Rate limit exceeded", "rate_limit_exceeded"),
        ("Connection timeout", "timeout"),
        ("Invalid API key", "invalid_api_key"),
        ("Quota exceeded", "quota_exceeded"),
        ("Server error 500", "server_error"),
        ("Unknown error", "unknown_error")
    ]

    all_passed = True
    for error_msg, expected_type in test_errors:
        try:
            error_type = screener._classify_error(Exception(error_msg))
            if error_type == expected_type:
                print(f"✅ '{error_msg}' -> {error_type}")
            else:
                print(f"❌ '{error_msg}' -> {error_type} (期望: {expected_type})")
                all_passed = False
        except Exception as e:
            print(f"❌ 錯誤分類失敗: {e}")
            all_passed = False

    return all_passed


def test_database_adapter_column_migration():
    """確保缺少欄位時能自動新增並寫入篩選結果"""
    print("\n=== 測試資料庫欄位補齊與寫入 ===")

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = Path(tmp.name)

    try:
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            CREATE TABLE urls (
                id INTEGER PRIMARY KEY,
                title TEXT,
                url TEXT,
                summary TEXT,
                published TEXT,
                result TEXT
            )
            """
        )
        conn.execute(
            "INSERT INTO urls (id, title, url, summary, published, result) VALUES (?, ?, ?, ?, ?, ?)",
            (1, "Test", "https://example.com", "Summary", datetime.now().isoformat(), None)
        )
        conn.commit()
        conn.close()

        adapter = DatabaseAdapter(str(db_path))
        screening_result = ScreeningResult(
            url_id=1,
            result="relevant",
            confidence="high",
            evaluated_at=datetime.now()
        )

        success = adapter.update_screening_results([screening_result])
        if not success:
            print("❌ 更新篩選結果失敗")
            return False

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(urls)")
        columns = {row[1] for row in cursor.fetchall()}
        assert {'result', 'confidence', 'evaluated_at'} <= columns

        cursor.execute("SELECT result, confidence, evaluated_at FROM urls WHERE id = 1")
        row = cursor.fetchone()
        conn.close()

        if row != None and row[0] == "relevant" and row[1] == "high" and row[2]:
            print("✅ 欄位補齊並成功寫入篩選結果")
            return True

        print("❌ 欄位補齊/寫入驗證失敗")
        return False

    finally:
        if db_path.exists():
            db_path.unlink()


def main():
    """運行所有測試"""
    print("Phase 17 核心組件單元測試")
    print("=" * 50)

    tests = [
        test_prompt_building,
        test_response_parsing,
        test_error_classification,
        test_database_adapter_column_migration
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
    print(f"測試結果: {passed}/{total} 通過")

    if passed == total:
        print("🎉 所有核心組件測試通過！")
        return True
    else:
        print("⚠️ 部分測試失敗，請檢查組件實現")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
