#!/usr/bin/env python3
"""
測試禁用邏輯修復：驗證永久錯誤計數條件是否正確
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

import unittest
import tempfile
import sqlite3
from datetime import datetime, timezone, timedelta
import health_utils


class TestDisableLogicFix(unittest.TestCase):
    """測試禁用邏輯修復"""
    
    def setUp(self):
        """測試前準備：創建臨時數據庫"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        self.db_path = self.temp_db.name
        
        # 初始化健康日誌表
        health_utils.ensure_health_schema(self.db_path)
        
        # 創建測試源
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        
        # 創建sources表（簡化版）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY,
                title TEXT,
                url TEXT,
                disabled INTEGER DEFAULT 0
            )
        ''')
        
        # 插入測試源
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (1, "Test Source 1", "http://test1.com")')
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (2, "Test Source 2", "http://test2.com")')
        cursor.execute('INSERT INTO sources (id, title, url) VALUES (3, "Test Source 3", "http://test3.com")')
        
        conn.commit()
        conn.close()
    
    def tearDown(self):
        """測試後清理"""
        os.unlink(self.db_path)
    
    def _create_run_and_logs(self, source_logs):
        """
        創建運行記錄和日誌
        source_logs: {source_id: [list of outcomes]}
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 創建運行記錄（3天前開始）
        start_time = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        cursor.execute(
            'INSERT INTO run_history (started_at, total_sources) VALUES (?, ?)',
            (start_time, len(source_logs))
        )
        run_id = cursor.lastrowid
        
        # 插入源日誌
        for source_id, outcomes in source_logs.items():
            for outcome in outcomes:
                cursor.execute(
                    'INSERT INTO fetch_logs (run_id, source_id, outcome) VALUES (?, ?, ?)',
                    (run_id, source_id, outcome)
                )
        
        conn.commit()
        conn.close()
        return run_id
    
    def test_permanent_error_threshold_respected(self):
        """測試永久錯誤閾值得到正確遵守"""
        # 源1：只有1次永久錯誤（不應被禁用）
        # 源2：有2次永久錯誤（應該被禁用）  
        # 源3：有1次永久錯誤 + 1次臨時錯誤（不應被禁用）
        
        source_logs = {
            1: ['error_perm'],  # 只有1次永久錯誤
            2: ['error_perm', 'error_perm'],  # 2次永久錯誤
            3: ['error_perm', 'error_temp']  # 1次永久 + 1次臨時
        }
        
        self._create_run_and_logs(source_logs)
        
        # 執行禁用邏輯
        result = health_utils.disable_consistently_failing_sources(
            days=14,
            min_attempts=5,
            perm_error_days=3,
            perm_error_attempts=2,  # 需要2次永久錯誤
            db_path=self.db_path
        )
        
        # 驗證結果
        self.assertEqual(result['permanent_disabled'], 1, "應該只禁用1個源（源2）")
        
        # 檢查數據庫狀態
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT disabled FROM sources WHERE id = 1')
        self.assertEqual(cursor.fetchone()[0], 0, "源1不應被禁用（只有1次永久錯誤）")
        
        cursor.execute('SELECT disabled FROM sources WHERE id = 2')
        self.assertEqual(cursor.fetchone()[0], 1, "源2應該被禁用（有2次永久錯誤）")
        
        cursor.execute('SELECT disabled FROM sources WHERE id = 3')
        self.assertEqual(cursor.fetchone()[0], 0, "源3不應被禁用（永久錯誤不足2次）")
        
        conn.close()
    
    def test_mixed_errors_not_counted_as_permanent(self):
        """測試混合錯誤類型不被計為永久錯誤"""
        # 源1：1次永久 + 多次其他錯誤，但永久錯誤不足2次
        source_logs = {
            1: ['error_perm', 'error_temp', 'error', 'error_auth']  # 只有1次永久錯誤
        }
        
        self._create_run_and_logs(source_logs)
        
        result = health_utils.disable_consistently_failing_sources(
            days=14,
            min_attempts=5,
            perm_error_days=3,
            perm_error_attempts=2,
            db_path=self.db_path
        )
        
        # 不應該禁用任何源
        self.assertEqual(result['permanent_disabled'], 0, "不應禁用任何源（永久錯誤不足2次）")
        
        # 檢查數據庫
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT disabled FROM sources WHERE id = 1')
        self.assertEqual(cursor.fetchone()[0], 0, "源1不應被禁用")
        conn.close()
    
    def test_success_prevents_permanent_disable(self):
        """測試成功記錄阻止永久禁用"""
        # 源1：2次永久錯誤 + 1次成功，不應被禁用
        source_logs = {
            1: ['error_perm', 'error_perm', 'success']  # 有成功記錄
        }
        
        self._create_run_and_logs(source_logs)
        
        result = health_utils.disable_consistently_failing_sources(
            days=14,
            min_attempts=5,
            perm_error_days=3,
            perm_error_attempts=2,
            db_path=self.db_path
        )
        
        # 不應該禁用（因為有成功記錄）
        self.assertEqual(result['permanent_disabled'], 0, "不應禁用有成功記錄的源")


def run_tests():
    """執行禁用邏輯修復測試"""
    print("🧪 執行禁用邏輯修復測試...")
    print("=" * 60)
    
    # 執行測試並捕獲結果
    suite = unittest.TestLoader().loadTestsFromTestCase(TestDisableLogicFix)
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    
    # 明確的測試結果摘要
    if result.wasSuccessful():
        print("✅ 禁用邏輯修復測試全部通過！")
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
                print(f"   - {test}: {traceback.split('AssertionError: ')[-1].split('\\n')[0]}")
        
        if result.errors:
            print("\n⚠️  錯誤詳情:")
            for test, traceback in result.errors:
                print(f"   - {test}: {traceback.split('\\n')[-2]}")
    
    print("\n💡 修復重點:")
    print("   - 永久錯誤計數條件：perm_err_cnt >= perm_error_attempts")
    print("   - 避免過早禁用：確保達到設定閾值才禁用")
    print("   - 成功記錄保護：有成功記錄的源不會被誤殺")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    run_tests()