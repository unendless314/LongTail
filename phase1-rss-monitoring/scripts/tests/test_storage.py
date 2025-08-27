#!/usr/bin/env python3
"""
Storage 模組單元測試
測試文章存儲、去重機制、潛在項目檢測和DRY_RUN模式
"""

import sys
import os
import unittest
import tempfile
import sqlite3
import logging
from unittest.mock import patch, Mock, MagicMock
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from storage import ArticleStorage
from dedup_utils import ContentDeduplicator
import config

# 設置測試日誌
logging.basicConfig(level=logging.WARNING)  # 減少測試期間的日誌噪音


class TestArticleStorage(unittest.TestCase):
    """Article Storage 單元測試類"""
    
    def setUp(self):
        """測試前設置"""
        # 創建臨時數據庫
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.setup_test_database()
        
        # 保存原始配置
        self.original_dry_run = config.DRY_RUN
        self.original_dedup_enabled = config.DEDUP_ENABLED
        
        # 創建mock去重器
        self.mock_deduplicator = Mock(spec=ContentDeduplicator)
        
    def tearDown(self):
        """測試後清理"""
        # 還原配置
        config.DRY_RUN = self.original_dry_run
        config.DEDUP_ENABLED = self.original_dedup_enabled
        
        # 清理數據庫
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def setup_test_database(self):
        """設置測試數據庫"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 創建sources表
            cursor.execute('''
                CREATE TABLE sources (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT UNIQUE NOT NULL,
                    last_checked TEXT,
                    disabled INTEGER DEFAULT 0
                )
            ''')
            
            # 創建articles表
            cursor.execute('''
                CREATE TABLE articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT UNIQUE NOT NULL,
                    content TEXT,
                    published TEXT,
                    created_at TEXT DEFAULT (datetime('now')),
                    FOREIGN KEY (source_id) REFERENCES sources (id)
                )
            ''')
            
            # 創建potential_projects表
            cursor.execute('''
                CREATE TABLE potential_projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id INTEGER NOT NULL,
                    project_name TEXT,
                    keywords_matched TEXT,
                    confidence TEXT,
                    detected_at TEXT DEFAULT (datetime('now')),
                    FOREIGN KEY (article_id) REFERENCES articles (id)
                )
            ''')
            
            # 插入測試數據
            cursor.execute('''
                INSERT INTO sources (id, title, url) VALUES 
                (1, 'Test Source 1', 'http://test1.com'),
                (2, 'Test Source 2', 'http://test2.com'),
                (3, 'Disabled Source', 'http://disabled.com')
            ''')
            
            cursor.execute('''
                UPDATE sources SET disabled = 1 WHERE id = 3
            ''')
            
            cursor.execute('''
                INSERT INTO articles (id, source_id, title, url, content) VALUES
                (1, 1, 'Test Article 1', 'http://test1.com/article1', 'Test content 1'),
                (2, 1, 'Test Article 2', 'http://test1.com/article2', 'Test content 2'),
                (3, 2, 'Test Article 3', 'http://test2.com/article3', 'Test content 3')
            ''')
            
            cursor.execute('''
                INSERT INTO potential_projects (article_id, project_name, keywords_matched, confidence) VALUES
                (1, 'TestCoin', 'token,blockchain', 'high'),
                (2, 'AnotherCoin', 'defi,swap', 'medium'),
                (3, 'LowCoin', 'crypto', 'low')
            ''')
            
            conn.commit()
    
    def test_storage_initialization_with_deduplicator(self):
        """測試帶去重器的storage初始化"""
        storage = ArticleStorage(self.db_path, self.mock_deduplicator)
        
        self.assertEqual(storage.db_path, self.db_path)
        self.assertEqual(storage.deduplicator, self.mock_deduplicator)
    
    def test_storage_initialization_without_deduplicator(self):
        """測試不帶去重器的storage初始化"""
        storage = ArticleStorage(self.db_path, None)
        
        self.assertEqual(storage.db_path, self.db_path)
        self.assertIsNone(storage.deduplicator)
    
    def test_get_sources_with_enabled_filter(self):
        """測試獲取啟用的RSS源"""
        storage = ArticleStorage(self.db_path, None)
        
        with sqlite3.connect(self.db_path) as conn:
            sources = storage.get_sources(conn)
            
            # 應該只返回啟用的源（id 1和2）
            self.assertEqual(len(sources), 2)
            source_ids = [source[0] for source in sources]
            self.assertIn(1, source_ids)
            self.assertIn(2, source_ids)
            self.assertNotIn(3, source_ids)  # 禁用的源不應包含
    
    def test_get_sources_fallback_without_disabled_column(self):
        """測試在沒有disabled欄位時的回退行為"""
        # 創建沒有disabled欄位的數據庫
        temp_fd, temp_path = tempfile.mkstemp()
        try:
            with sqlite3.connect(temp_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE sources (
                        id INTEGER PRIMARY KEY,
                        title TEXT NOT NULL,
                        url TEXT UNIQUE NOT NULL
                    )
                ''')
                cursor.execute('''
                    INSERT INTO sources (id, title, url) VALUES 
                    (1, 'Source 1', 'http://test1.com'),
                    (2, 'Source 2', 'http://test2.com')
                ''')
                conn.commit()
                
                storage = ArticleStorage(temp_path, None)
                sources = storage.get_sources(conn)
                
                # 應該返回所有源
                self.assertEqual(len(sources), 2)
        finally:
            os.close(temp_fd)
            os.unlink(temp_path)
    
    def test_get_statistics(self):
        """測試統計信息獲取"""
        storage = ArticleStorage(self.db_path, None)
        
        with sqlite3.connect(self.db_path) as conn:
            stats = storage.get_statistics(conn)
            
            self.assertEqual(stats['total_articles'], 3)
            self.assertEqual(stats['total_projects'], 3)
            
            # 檢查置信度統計
            confidence_stats = stats['confidence_stats']
            confidence_dict = dict(confidence_stats)
            
            self.assertEqual(confidence_dict['high'], 1)
            self.assertEqual(confidence_dict['medium'], 1)
            self.assertEqual(confidence_dict['low'], 1)
    
    def test_update_source_check_time_normal_mode(self):
        """測試正常模式下的源檢查時間更新"""
        config.DRY_RUN = False
        storage = ArticleStorage(self.db_path, None)
        
        with sqlite3.connect(self.db_path) as conn:
            # 更新前檢查時間
            cursor = conn.cursor()
            cursor.execute('SELECT last_checked FROM sources WHERE id = 1')
            before_update = cursor.fetchone()[0]
            self.assertIsNone(before_update)
            
            # 執行更新
            storage.update_source_check_time(conn, 1)
            
            # 檢查更新後
            cursor.execute('SELECT last_checked FROM sources WHERE id = 1')
            after_update = cursor.fetchone()[0]
            self.assertIsNotNone(after_update)
            
            # 驗證時間格式
            try:
                datetime.fromisoformat(after_update.replace('Z', '+00:00'))
            except ValueError:
                self.fail("時間格式不正確")
    
    def test_update_source_check_time_dry_run_mode(self):
        """測試DRY_RUN模式下的源檢查時間更新"""
        config.DRY_RUN = True
        storage = ArticleStorage(self.db_path, None)
        
        with sqlite3.connect(self.db_path) as conn:
            # 執行更新（應該被跳過）
            storage.update_source_check_time(conn, 1)
            
            # 檢查沒有更新
            cursor = conn.cursor()
            cursor.execute('SELECT last_checked FROM sources WHERE id = 1')
            result = cursor.fetchone()[0]
            self.assertIsNone(result)  # 應該仍為NULL
    
    @patch('analysis.detect_keywords')
    @patch('analysis.check_negative_keywords')
    @patch('analysis.extract_project_name')
    def test_save_article_with_deduplicator_success(self, mock_extract_name, mock_check_negative, mock_detect_keywords):
        """測試使用去重器成功保存文章"""
        config.DEDUP_ENABLED = True
        config.DRY_RUN = False
        
        # 設置模擬返回值
        mock_detect_keywords.return_value = (['token', 'blockchain'], 'high')
        mock_check_negative.return_value = []
        mock_extract_name.return_value = 'NewTestCoin'
        
        # 設置去重器模擬
        self.mock_deduplicator.save_article_with_dedup_info.return_value = (True, 10, 'new')
        
        storage = ArticleStorage(self.db_path, self.mock_deduplicator)
        
        entry = {
            'title': 'New Token Launch',
            'link': 'http://test.com/new-token',
            'summary': 'A new <b>blockchain</b> token is launching'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertTrue(result)
            
            # 驗證去重器被調用
            self.mock_deduplicator.save_article_with_dedup_info.assert_called_once()
            
            # 驗證分析函數被調用
            mock_detect_keywords.assert_called_once()
            mock_extract_name.assert_called_once()
            
            # 檢查潛在項目是否被保存
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM potential_projects WHERE project_name = ?', ('NewTestCoin',))
            count = cursor.fetchone()[0]
            self.assertEqual(count, 1)
    
    @patch('analysis.detect_keywords')
    def test_save_article_with_deduplicator_duplicate(self, mock_detect_keywords):
        """測試去重器檢測到重複文章"""
        config.DEDUP_ENABLED = True
        
        # 設置去重器返回重複
        self.mock_deduplicator.save_article_with_dedup_info.return_value = (False, None, 'url_duplicate')
        
        storage = ArticleStorage(self.db_path, self.mock_deduplicator)
        
        entry = {
            'title': 'Duplicate Article',
            'link': 'http://test.com/duplicate',
            'summary': 'This is a duplicate'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertFalse(result)
            # 不應該調用關鍵字檢測
            mock_detect_keywords.assert_not_called()
    
    @patch('analysis.detect_keywords')
    @patch('analysis.check_negative_keywords')
    def test_save_article_with_negative_keywords(self, mock_check_negative, mock_detect_keywords):
        """測試負面關鍵字過濾"""
        config.DEDUP_ENABLED = True
        config.DRY_RUN = False
        
        # 設置模擬返回值
        mock_detect_keywords.return_value = (['token'], 'medium')
        mock_check_negative.return_value = ['scam', 'fake']
        
        self.mock_deduplicator.save_article_with_dedup_info.return_value = (True, 10, 'new')
        
        storage = ArticleStorage(self.db_path, self.mock_deduplicator)
        
        entry = {
            'title': 'Scam Token Alert',
            'link': 'http://test.com/scam-token',
            'summary': 'This is a fake token scam'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertTrue(result)  # 文章保存成功
            
            # 但不應該創建潛在項目（被負面關鍵字過濾）
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM potential_projects WHERE article_id = 10')
            count = cursor.fetchone()[0]
            self.assertEqual(count, 0)
    
    @patch('analysis.detect_keywords')
    @patch('analysis.extract_project_name')
    def test_save_article_dry_run_mode(self, mock_extract_name, mock_detect_keywords):
        """測試DRY_RUN模式下的文章保存"""
        config.DEDUP_ENABLED = True
        config.DRY_RUN = True
        
        mock_detect_keywords.return_value = (['defi'], 'high')
        mock_extract_name.return_value = 'DryRunCoin'
        
        self.mock_deduplicator.save_article_with_dedup_info.return_value = (True, 20, 'new')
        
        storage = ArticleStorage(self.db_path, self.mock_deduplicator)
        
        entry = {
            'title': 'DryRun Test',
            'link': 'http://test.com/dryrun',
            'summary': 'Testing DRY_RUN mode'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertTrue(result)
            
            # DRY_RUN模式下不應該插入潛在項目
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM potential_projects WHERE project_name = ?', ('DryRunCoin',))
            count = cursor.fetchone()[0]
            self.assertEqual(count, 0)
    
    def test_save_article_without_deduplicator_success(self):
        """測試不使用去重器的文章保存"""
        config.DEDUP_ENABLED = False
        
        storage = ArticleStorage(self.db_path, None)
        
        entry = {
            'title': 'Traditional Save',
            'link': 'http://test.com/traditional',
            'summary': 'Testing traditional save method'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            with patch('analysis.detect_keywords') as mock_detect:
                mock_detect.return_value = ([], 'low')  # 無關鍵字匹配
                
                result = storage.save_article(conn, 1, entry)
                
                self.assertTrue(result)
                
                # 檢查文章是否被插入
                cursor = conn.cursor()
                cursor.execute('SELECT COUNT(*) FROM articles WHERE title = ?', ('Traditional Save',))
                count = cursor.fetchone()[0]
                self.assertEqual(count, 1)
    
    def test_save_article_without_deduplicator_duplicate(self):
        """測試不使用去重器時的重複文章處理"""
        config.DEDUP_ENABLED = False
        
        storage = ArticleStorage(self.db_path, None)
        
        # 使用已存在的URL
        entry = {
            'title': 'Duplicate URL Test',
            'link': 'http://test1.com/article1',  # 已存在的URL
            'summary': 'This should be rejected due to unique constraint'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertFalse(result)  # 應該因重複URL失敗
    
    @patch('analysis.detect_keywords')
    def test_save_article_no_keywords_matched(self, mock_detect_keywords):
        """測試無關鍵字匹配的文章保存"""
        config.DEDUP_ENABLED = False
        
        mock_detect_keywords.return_value = ([], 'low')  # 無匹配關鍵字
        
        storage = ArticleStorage(self.db_path, None)
        
        entry = {
            'title': 'No Keywords Article',
            'link': 'http://test.com/no-keywords',
            'summary': 'This article has no relevant keywords'
        }
        
        with sqlite3.connect(self.db_path) as conn:
            result = storage.save_article(conn, 1, entry)
            
            self.assertTrue(result)  # 文章保存成功
            
            # 但不應該創建潛在項目
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM potential_projects')
            initial_count = cursor.fetchone()[0]
            
            # 檢查沒有新增潛在項目
            cursor.execute('SELECT COUNT(*) FROM articles WHERE title = ?', ('No Keywords Article',))
            article_count = cursor.fetchone()[0]
            self.assertEqual(article_count, 1)
            
            # 潛在項目數量應該沒有增加
            cursor.execute('SELECT COUNT(*) FROM potential_projects')
            final_count = cursor.fetchone()[0]
            self.assertEqual(final_count, initial_count)
    
    def test_save_article_with_published_time(self):
        """測試帶發布時間的文章保存"""
        config.DEDUP_ENABLED = False
        
        storage = ArticleStorage(self.db_path, None)
        
        # 創建mock entry對象模擬feedparser的結構
        class MockEntry:
            def __init__(self):
                self.data = {
                    'title': 'Article with Time',
                    'link': 'http://test.com/with-time',
                    'summary': 'Article with published time'
                }
                self.published_parsed = (2024, 8, 27, 12, 0, 0, 0, 240, 0)  # 時間元組
                
            def get(self, key, default=None):
                return self.data.get(key, default)
        
        mock_entry = MockEntry()
        
        with sqlite3.connect(self.db_path) as conn:
            with patch('analysis.detect_keywords') as mock_detect:
                mock_detect.return_value = ([], 'low')
                
                result = storage.save_article(conn, 1, mock_entry)
                
                self.assertTrue(result)
                
                # 檢查發布時間是否正確保存
                cursor = conn.cursor()
                cursor.execute('SELECT published FROM articles WHERE title = ?', ('Article with Time',))
                published = cursor.fetchone()[0]
                self.assertIsNotNone(published)
                self.assertIn('2024-08-27', published)


def run_tests():
    """執行所有測試"""
    print("🧪 執行 Article Storage 模組單元測試...")
    print("=" * 60)
    
    # 創建測試套件
    suite = unittest.TestLoader().loadTestsFromTestCase(TestArticleStorage)
    
    # 執行測試
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 輸出測試結果摘要
    print("=" * 60)
    if result.wasSuccessful():
        print("✅ 所有測試通過！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun} 個")
        print(f"   - 失敗: 0 個")
        print(f"   - 錯誤: 0 個")
    else:
        print("❌ 測試失敗！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun - len(result.failures) - len(result.errors)} 個")
        print(f"   - 失敗: {len(result.failures)} 個")
        print(f"   - 錯誤: {len(result.errors)} 個")
        
        if result.failures:
            print("\n失敗的測試:")
            for test, traceback in result.failures:
                print(f"  - {test}: {traceback.split('AssertionError: ')[-1].split('\\n')[0] if 'AssertionError:' in traceback else 'Unknown failure'}")
        
        if result.errors:
            print("\n錯誤的測試:")
            for test, traceback in result.errors:
                print(f"  - {test}: {traceback.split('Exception: ')[-1].split('\\n')[0] if 'Exception:' in traceback else 'Unknown error'}")
    
    print("\n💡 提示: 這些測試涵蓋了storage模組的主要功能")
    print("🔧 包括DRY_RUN模式、去重機制、潛在項目檢測和統計查詢")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)