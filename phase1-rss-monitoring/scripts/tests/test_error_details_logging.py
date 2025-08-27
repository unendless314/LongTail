#!/usr/bin/env python3
"""
測試錯誤詳情記錄到fetch_logs表功能
驗證錯誤信息正確存儲並可用於分析
"""

import sys
import os
import tempfile
import sqlite3

# 添加項目根目錄到 Python 路徑
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
sys.path.insert(0, project_root)

import unittest
from unittest.mock import Mock
import urllib.error

import health_utils

class TestErrorDetailsLogging(unittest.TestCase):
    """測試錯誤詳情記錄功能"""

    def setUp(self):
        """設置臨時測試資料庫"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.temp_db.close()
        self.db_path = self.temp_db.name
        
        # 初始化測試資料庫
        health_utils.ensure_health_schema(self.db_path)
        
        # 添加測試用源
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        cursor.execute('CREATE TABLE IF NOT EXISTS sources (id INTEGER PRIMARY KEY, title TEXT, url TEXT)')
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (1, "Test Source 1", "http://test1.com")')
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (2, "Test Source 2", "http://test2.com")')
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (3, "Test Source 3", "http://test3.com")')
        conn.commit()
        conn.close()

    def tearDown(self):
        """清理測試資料庫"""
        try:
            os.unlink(self.db_path)
        except:
            pass

    def test_schema_migration(self):
        """測試資料庫架構遷移"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 檢查 error_details 欄位是否存在
        cursor.execute("PRAGMA table_info(fetch_logs)")
        columns = [row[1] for row in cursor.fetchall()]
        
        self.assertIn('error_details', columns, "error_details 欄位應該已添加到 fetch_logs 表")
        
        conn.close()

    def test_http_error_details_logging(self):
        """測試HTTP錯誤詳情記錄"""
        # 創建測試運行
        run_id = health_utils.begin_run(1, self.db_path)
        
        # 創建HTTP錯誤
        http_error = urllib.error.HTTPError(
            url="https://test.com/feed.xml",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None
        )
        
        # 記錄錯誤
        health_utils.record_fetch_result(
            run_id=run_id,
            source_id=1,
            outcome="error",
            new_articles=0,
            db_path=self.db_path,
            error_details=http_error
        )
        
        # 驗證錯誤詳情已記錄
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT outcome, error_details FROM fetch_logs WHERE run_id = ? AND source_id = ?", 
                      (run_id, 1))
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        outcome, error_details = result
        
        # 檢查自動分類
        self.assertEqual(outcome, 'error_perm', "HTTP 404 應該被分類為永久錯誤")
        
        # 檢查錯誤詳情
        self.assertIn('HTTPError:', error_details)
        self.assertIn('HTTP Error 404: Not Found', error_details)

    def test_timeout_error_details_logging(self):
        """測試超時錯誤詳情記錄"""
        run_id = health_utils.begin_run(1, self.db_path)
        
        # 創建超時錯誤
        timeout_error = TimeoutError("Connection timed out after 30 seconds")
        
        # 記錄錯誤
        health_utils.record_fetch_result(
            run_id=run_id,
            source_id=1,
            outcome="error",
            new_articles=0,
            db_path=self.db_path,
            error_details=timeout_error
        )
        
        # 驗證錯誤詳情
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT outcome, error_details FROM fetch_logs WHERE run_id = ? AND source_id = ?", 
                      (run_id, 1))
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        outcome, error_details = result
        
        # 檢查自動分類
        self.assertEqual(outcome, 'error_temp', "超時錯誤應該被分類為臨時錯誤")
        
        # 檢查錯誤詳情
        self.assertIn('TimeoutError:', error_details)
        self.assertIn('Connection timed out after 30 seconds', error_details)

    def test_string_error_details_logging(self):
        """測試字符串錯誤詳情記錄"""
        run_id = health_utils.begin_run(1, self.db_path)
        
        # 記錄字符串格式的錯誤
        error_message = "DNS resolution failed: NXDOMAIN"
        
        health_utils.record_fetch_result(
            run_id=run_id,
            source_id=1,
            outcome="error",
            new_articles=0,
            db_path=self.db_path,
            error_details=error_message
        )
        
        # 驗證錯誤詳情
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT outcome, error_details FROM fetch_logs WHERE run_id = ? AND source_id = ?", 
                      (run_id, 1))
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        outcome, error_details = result
        
        # 檢查自動分類
        self.assertEqual(outcome, 'error_perm', "NXDOMAIN 應該被分類為永久錯誤")
        
        # 檢查錯誤詳情
        self.assertEqual(error_details, error_message)

    def test_successful_operation_no_error_details(self):
        """測試成功操作不記錄錯誤詳情"""
        run_id = health_utils.begin_run(1, self.db_path)
        
        # 記錄成功操作
        health_utils.record_fetch_result(
            run_id=run_id,
            source_id=1,
            outcome="success",
            new_articles=5,
            db_path=self.db_path,
            error_details=None
        )
        
        # 驗證無錯誤詳情
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT outcome, error_details FROM fetch_logs WHERE run_id = ? AND source_id = ?", 
                      (run_id, 1))
        result = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(result)
        outcome, error_details = result
        
        self.assertEqual(outcome, 'success')
        self.assertIsNone(error_details)

    def test_error_details_query_and_analysis(self):
        """測試錯誤詳情查詢和分析功能"""
        run_id = health_utils.begin_run(3, self.db_path)
        
        # 記錄多種類型錯誤
        test_errors = [
            (1, urllib.error.HTTPError("http://test1.com", 404, "Not Found", {}, None)),
            (1, urllib.error.HTTPError("http://test2.com", 500, "Internal Server Error", {}, None)),  
            (1, TimeoutError("Connection timed out")),
        ]
        
        for i, error in enumerate(test_errors, 1):
            health_utils.record_fetch_result(
                run_id=run_id,
                source_id=i,
                outcome="error",
                new_articles=0,
                db_path=self.db_path,
                error_details=error
            )
        
        # 查詢錯誤統計
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT outcome, COUNT(*) as count, error_details
            FROM fetch_logs 
            WHERE run_id = ? 
            GROUP BY outcome, error_details
            ORDER BY count DESC
        """, (run_id,))
        results = cursor.fetchall()
        conn.close()
        
        # 驗證結果
        self.assertEqual(len(results), 3, "應該有3種不同的錯誤記錄")
        
        # 檢查每種錯誤類型都有相應的詳情
        for outcome, count, error_details in results:
            self.assertIsNotNone(error_details)
            self.assertGreater(len(error_details), 0)

def run_tests():
    """運行所有測試"""
    print("🧪 開始測試錯誤詳情記錄到 fetch_logs 表功能...")
    print("=" * 60)
    
    # 執行測試並捕獲結果
    suite = unittest.TestLoader().loadTestsFromTestCase(TestErrorDetailsLogging)
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    
    # 明確的測試結果摘要
    if result.wasSuccessful():
        print("✅ 所有錯誤詳情記錄測試通過！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun} 個")
        print(f"   - 失敗: 0 個")
        print(f"   - 錯誤: 0 個")
    else:
        print("❌ 測試存在問題！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun - len(result.failures) - len(result.errors)} 個")
        print(f"   - 失敗: {len(result.failures)} 個")
        print(f"   - 錯誤: {len(result.errors)} 個")
        
        if result.failures:
            print("\n📋 失敗詳情:")
            for test, traceback in result.failures:
                error_line = traceback.split('AssertionError: ')[-1].split('\n')[0] if 'AssertionError:' in traceback else "Unknown failure"
                print(f"   - {test}: {error_line}")
        
        if result.errors:
            print("\n⚠️  錯誤詳情:")
            for test, traceback in result.errors:
                error_line = traceback.split('\n')[-2] if len(traceback.split('\n')) >= 2 else "Unknown error"
                print(f"   - {test}: {error_line}")
    
    print("\n💡 功能說明:")
    print("   - 新增 error_details 欄位到 fetch_logs 表")
    print("   - 自動記錄詳細錯誤信息用於分析")
    print("   - 支持異常對象和字符串格式錯誤")
    print("   - 配合智能錯誤分類優化源管理")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    run_tests()