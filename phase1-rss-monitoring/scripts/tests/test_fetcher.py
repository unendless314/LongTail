#!/usr/bin/env python3
"""
Fetcher 模組單元測試
測試RSS抓取器的整合路徑、304響應處理和錯誤詳情捕獲
"""

import sys
import os
import unittest
import tempfile
import sqlite3
import logging
from unittest.mock import patch, Mock, MagicMock

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from fetcher import RSSFetcher
from etag_utils import ETagFetchResult
import config

# 設置測試日誌
logging.basicConfig(level=logging.WARNING)  # 減少測試期間的日誌噪音


class TestRSSFetcher(unittest.TestCase):
    """RSS Fetcher 單元測試類"""
    
    def setUp(self):
        """測試前設置"""
        # 創建臨時數據庫
        self.db_fd, self.db_path = tempfile.mkstemp()
        self.setup_test_database()
        
        # 保存原始配置
        self.original_etag_enabled = config.ETAG_ENABLED
        self.original_retry_enabled = config.RETRY_ENABLED
        
    def tearDown(self):
        """測試後清理"""
        # 還原配置
        config.ETAG_ENABLED = self.original_etag_enabled
        config.RETRY_ENABLED = self.original_retry_enabled
        
        # 清理數據庫
        os.close(self.db_fd)
        os.unlink(self.db_path)
    
    def setup_test_database(self):
        """設置測試數據庫"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE etag_cache (
                    source_id INTEGER PRIMARY KEY,
                    etag TEXT,
                    last_modified TEXT,
                    last_fetch_time TEXT,
                    fetch_status TEXT,
                    response_size INTEGER,
                    content_length INTEGER,
                    bandwidth_saved INTEGER DEFAULT 0
                )
            ''')
            conn.commit()
    
    def test_fetcher_initialization_with_etag_enabled(self):
        """測試啟用ETag時的fetcher初始化"""
        config.ETAG_ENABLED = True
        config.RETRY_ENABLED = True
        
        fetcher = RSSFetcher(self.db_path)
        
        self.assertIsNotNone(fetcher.etag_manager)
        self.assertIsNotNone(fetcher.retry_config)
        self.assertEqual(fetcher.db_path, self.db_path)
    
    def test_fetcher_initialization_with_etag_disabled(self):
        """測試禁用ETag時的fetcher初始化"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = False
        
        fetcher = RSSFetcher(self.db_path)
        
        self.assertIsNone(fetcher.etag_manager)
        self.assertIsNone(fetcher.retry_config)
        self.assertEqual(fetcher.db_path, self.db_path)
    
    @patch('fetcher.fetch_rss_with_etag')
    def test_fetch_feed_with_etag_success(self, mock_etag_fetch):
        """測試ETag抓取成功路徑"""
        config.ETAG_ENABLED = True
        
        # 模擬ETag抓取成功
        mock_feed = Mock()
        mock_etag_fetch.return_value = ETagFetchResult(
            status_code=200,
            feed_data=mock_feed,
            error_details=None,
            etag='test-etag',
            last_modified='test-modified',
            bytes_saved=0
        )
        
        fetcher = RSSFetcher(self.db_path)
        result = fetcher.fetch_feed('http://test.com/feed', source_id=1)
        
        self.assertEqual(result, mock_feed)
        mock_etag_fetch.assert_called_once()
    
    @patch('fetcher.fetch_rss_with_etag')
    def test_fetch_feed_with_etag_304_not_modified(self, mock_etag_fetch):
        """測試ETag 304 Not Modified響應"""
        config.ETAG_ENABLED = True
        
        # 模擬304響應
        mock_etag_fetch.return_value = ETagFetchResult(
            status_code=304,
            feed_data=None,
            error_details=None,
            etag='test-etag',
            last_modified='test-modified',
            bytes_saved=1024
        )
        
        fetcher = RSSFetcher(self.db_path)
        result = fetcher.fetch_feed('http://test.com/feed', source_id=1)
        
        self.assertIsNone(result)
        mock_etag_fetch.assert_called_once()
    
    @patch('fetcher.fetch_rss_with_etag')
    def test_fetch_feed_with_etag_304_error_details(self, mock_etag_fetch):
        """測試ETag 304響應包含錯誤詳情"""
        config.ETAG_ENABLED = True
        
        # 模擬304響應
        mock_etag_fetch.return_value = ETagFetchResult(
            status_code=304,
            feed_data=None,
            error_details=None,
            etag='test-etag',
            last_modified='test-modified',
            bytes_saved=1024
        )
        
        fetcher = RSSFetcher(self.db_path)
        feed, error = fetcher.fetch_feed('http://test.com/feed', source_id=1, include_error_details=True)
        
        self.assertIsNone(feed)
        self.assertIsNone(error)  # 304是正常情況，沒有錯誤
        mock_etag_fetch.assert_called_once()
    
    @patch('fetcher.fetch_rss_with_etag')
    @patch('fetcher.retry_rss_fetch')
    def test_fetch_feed_etag_fallback_to_retry(self, mock_retry_fetch, mock_etag_fetch):
        """測試ETag失敗時回退到重試機制"""
        config.ETAG_ENABLED = True
        config.RETRY_ENABLED = True
        
        # 模擬ETag失敗
        test_error = Exception("ETag fetch failed")
        mock_etag_fetch.return_value = ETagFetchResult(
            status_code=500,
            feed_data=None,
            error_details=test_error,
            etag=None,
            last_modified=None,
            bytes_saved=0
        )
        
        # 模擬重試成功
        mock_feed = Mock()
        mock_retry_fetch.return_value = mock_feed
        
        fetcher = RSSFetcher(self.db_path)
        result = fetcher.fetch_feed('http://test.com/feed', source_id=1)
        
        self.assertEqual(result, mock_feed)
        mock_etag_fetch.assert_called_once()
        mock_retry_fetch.assert_called_once()
    
    def test_fetch_feed_retry_with_error_details(self):
        """測試重試機制包含錯誤詳情"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = True
        
        fetcher = RSSFetcher(self.db_path)
        
        # 使用patch.object來模擬動態導入的函數
        with patch('retry_utils.retry_rss_fetch_with_error_details') as mock_retry_with_error:
            mock_feed = Mock()
            test_error = Exception("Network timeout")
            mock_retry_with_error.return_value = (mock_feed, test_error)
            
            feed, error = fetcher.fetch_feed('http://test.com/feed', include_error_details=True)
            
            self.assertEqual(feed, mock_feed)
            self.assertEqual(error, test_error)
            mock_retry_with_error.assert_called_once()
    
    @patch('feedparser.parse')
    def test_fetch_feed_fallback_to_basic_parsing(self, mock_feedparser):
        """測試回退到基本feedparser解析"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = False
        
        mock_feed = Mock()
        mock_feed.bozo = False
        mock_feedparser.return_value = mock_feed
        
        fetcher = RSSFetcher(self.db_path)
        result = fetcher.fetch_feed('http://test.com/feed')
        
        self.assertEqual(result, mock_feed)
        mock_feedparser.assert_called_once_with('http://test.com/feed')
    
    @patch('feedparser.parse')
    def test_fetch_feed_basic_parsing_with_bozo_warning(self, mock_feedparser):
        """測試基本解析時的bozo警告處理"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = False
        
        mock_feed = Mock()
        mock_feed.bozo = True
        mock_feed.bozo_exception = Exception("XML parsing warning")
        mock_feedparser.return_value = mock_feed
        
        fetcher = RSSFetcher(self.db_path)
        feed, error = fetcher.fetch_feed('http://test.com/feed', include_error_details=True)
        
        self.assertEqual(feed, mock_feed)
        self.assertEqual(error, mock_feed.bozo_exception)
    
    @patch('feedparser.parse')
    def test_fetch_feed_basic_parsing_exception(self, mock_feedparser):
        """測試基本解析時的異常處理"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = False
        
        test_error = Exception("Network error")
        mock_feedparser.side_effect = test_error
        
        fetcher = RSSFetcher(self.db_path)
        feed, error = fetcher.fetch_feed('http://test.com/feed', include_error_details=True)
        
        self.assertIsNone(feed)
        self.assertEqual(error, test_error)
    
    def test_fetch_feed_with_error_info_wrapper(self):
        """測試fetch_feed_with_error_info包裝方法"""
        config.ETAG_ENABLED = False
        config.RETRY_ENABLED = False
        
        fetcher = RSSFetcher(self.db_path)
        
        # 使用patch測試包裝方法
        with patch.object(fetcher, 'fetch_feed') as mock_fetch:
            mock_feed = Mock()
            test_error = Exception("test error")
            mock_fetch.return_value = (mock_feed, test_error)
            
            result = fetcher.fetch_feed_with_error_info('http://test.com/feed', source_id=1)
            
            self.assertEqual(result, (mock_feed, test_error))
            mock_fetch.assert_called_once_with('http://test.com/feed', 1, include_error_details=True)
    
    def test_is_feed_not_modified_with_etag_enabled(self):
        """測試ETag啟用時的is_feed_not_modified方法"""
        config.ETAG_ENABLED = True
        
        fetcher = RSSFetcher(self.db_path)
        
        # 模擬ETag管理器返回304狀態
        with patch.object(fetcher.etag_manager, 'get_source_etag_info') as mock_get_info:
            mock_get_info.return_value = {'fetch_status': 'not_modified'}
            
            result = fetcher.is_feed_not_modified(1)
            self.assertTrue(result)
            
            mock_get_info.return_value = {'fetch_status': 'success'}
            result = fetcher.is_feed_not_modified(1)
            self.assertFalse(result)
    
    def test_is_feed_not_modified_with_etag_disabled(self):
        """測試ETag禁用時的is_feed_not_modified方法"""
        config.ETAG_ENABLED = False
        
        fetcher = RSSFetcher(self.db_path)
        result = fetcher.is_feed_not_modified(1)
        
        self.assertFalse(result)  # ETag禁用時總是返回False


def run_tests():
    """執行所有測試"""
    print("🧪 執行 RSS Fetcher 模組單元測試...")
    print("=" * 60)
    
    # 創建測試套件
    suite = unittest.TestLoader().loadTestsFromTestCase(TestRSSFetcher)
    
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
    
    print("\n💡 提示: 這些測試涵蓋了fetcher模組的主要功能路徑")
    print("🔧 包括ETag整合、重試機制、錯誤處理和304響應處理")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)