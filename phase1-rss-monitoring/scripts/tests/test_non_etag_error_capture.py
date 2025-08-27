#!/usr/bin/env python3
"""
測試改善非ETag路徑錯誤捕獲功能
驗證錯誤分類在回退路徑中正常工作
"""

import sys
import os

# 添加項目根目錄到 Python 路徑
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
sys.path.insert(0, project_root)

import unittest
from unittest.mock import Mock, patch
import logging

from main import RSSMonitor
import health_utils
import config
from retry_utils import retry_rss_fetch_with_error_details
import urllib.error

# 設置測試日誌
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TestNonEtagErrorCapture(unittest.TestCase):
    """測試改善非ETag路徑錯誤捕獲修復"""

    def setUp(self):
        self.monitor = RSSMonitor()
        # 禁用實際的ETag功能以測試回退路徑
        self.monitor.etag_manager = None

    def test_error_classification_in_retry_path(self):
        """測試重試機制路徑中的錯誤分類"""
        
        # 模擬404錯誤（永久錯誤）
        http_404_error = urllib.error.HTTPError(
            url="https://example.com/feed.xml",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None
        )
        
        with patch('retry_utils.feedparser.parse') as mock_parse:
            mock_parse.side_effect = http_404_error
            
            feed, error_details = retry_rss_fetch_with_error_details(
                "https://example.com/feed.xml",
                config=None
            )
            
            # 驗證返回結果
            self.assertIsNone(feed)
            self.assertIsNotNone(error_details)
            self.assertEqual(str(error_details), "HTTP Error 404: Not Found")
            
            # 驗證錯誤分類
            classified_error = health_utils.classify_error(error_details)
            self.assertEqual(classified_error, 'error_perm')
            
            logger.info(f"✅ HTTP 404錯誤正確分類為: {classified_error}")

    def test_error_classification_in_traditional_path(self):
        """測試傳統抓取路徑中的錯誤分類"""
        
        # 創建一個禁用重試的監控器
        monitor = RSSMonitor()
        monitor.retry_config = None
        monitor.etag_manager = None
        
        with patch('feedparser.parse') as mock_parse:
            # 模擬超時錯誤（臨時錯誤）
            timeout_error = TimeoutError("Connection timed out")
            mock_parse.side_effect = timeout_error
            
            feed, error_details = monitor.fetch_feed_with_error_info(
                "https://example.com/feed.xml"
            )
            
            # 驗證返回結果
            self.assertIsNone(feed)
            self.assertIsNotNone(error_details)
            self.assertIn("Connection timed out", str(error_details))
            
            # 驗證錯誤分類
            classified_error = health_utils.classify_error(error_details)
            self.assertEqual(classified_error, 'error_temp')
            
            logger.info(f"✅ 超時錯誤正確分類為: {classified_error}")

    def test_feed_parse_bozo_error_handling(self):
        """測試feedparser bozo錯誤的處理"""
        
        # 創建mock feed對象，包含bozo錯誤
        mock_feed = Mock()
        mock_feed.bozo = True
        mock_feed.bozo_exception = urllib.error.HTTPError(
            url="https://example.com/feed.xml",
            code=500,
            msg="Internal Server Error", 
            hdrs={},
            fp=None
        )
        mock_feed.entries = []
        
        with patch('feedparser.parse', return_value=mock_feed):
            monitor = RSSMonitor()
            monitor.retry_config = None
            monitor.etag_manager = None
            
            feed, error_details = monitor.fetch_feed_with_error_info(
                "https://example.com/feed.xml"
            )
            
            # 驗證返回結果
            self.assertIsNotNone(feed)  # feed應該被返回，雖然有錯誤
            self.assertIsNotNone(error_details)  # 但錯誤詳情也應該被捕獲
            
            # 驗證錯誤分類
            classified_error = health_utils.classify_error(error_details)
            self.assertEqual(classified_error, 'error_temp')  # 500是臨時錯誤
            
            logger.info(f"✅ Bozo HTTP 500錯誤正確分類為: {classified_error}")

    def test_successful_feed_no_error(self):
        """測試成功抓取時沒有錯誤詳情"""
        
        # 創建mock成功的feed對象
        mock_feed = Mock()
        mock_feed.bozo = False
        mock_feed.entries = [Mock()]
        
        with patch('feedparser.parse', return_value=mock_feed):
            monitor = RSSMonitor()
            monitor.retry_config = None
            monitor.etag_manager = None
            
            feed, error_details = monitor.fetch_feed_with_error_info(
                "https://example.com/feed.xml"
            )
            
            # 驗證返回結果
            self.assertIsNotNone(feed)
            self.assertIsNone(error_details)  # 成功時應該沒有錯誤詳情
            
            logger.info("✅ 成功抓取時正確返回 None 錯誤詳情")

def run_tests():
    """運行所有測試"""
    logger.info("🧪 開始測試改善非ETag路徑錯誤捕獲功能...")
    logger.info("=" * 60)
    
    # 執行測試並捕獲結果
    suite = unittest.TestLoader().loadTestsFromTestCase(TestNonEtagErrorCapture)
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    logger.info("\n" + "=" * 60)
    
    # 明確的測試結果摘要
    if result.wasSuccessful():
        logger.info("✅ 所有非ETag路徑錯誤捕獲測試通過！")
        logger.info(f"   - 總共執行: {result.testsRun} 個測試")
        logger.info(f"   - 成功: {result.testsRun} 個")
        logger.info(f"   - 失敗: 0 個")
        logger.info(f"   - 錯誤: 0 個")
    else:
        logger.error("❌ 測試存在問題！")
        logger.error(f"   - 總共執行: {result.testsRun} 個測試")
        logger.error(f"   - 成功: {result.testsRun - len(result.failures) - len(result.errors)} 個")
        logger.error(f"   - 失敗: {len(result.failures)} 個")
        logger.error(f"   - 錯誤: {len(result.errors)} 個")
        
        if result.failures:
            logger.error("\n📋 失敗詳情:")
            for test, traceback in result.failures:
                logger.error(f"   - {test}: {traceback.split('AssertionError: ')[-1].split('\n')[0] if 'AssertionError:' in traceback else 'Unknown failure'}")
        
        if result.errors:
            logger.error("\n⚠️  錯誤詳情:")
            for test, traceback in result.errors:
                error_line = traceback.split('\n')[-2] if len(traceback.split('\n')) >= 2 else "Unknown error"
                logger.error(f"   - {test}: {error_line}")
    
    logger.info("\n💡 修復功能說明:")
    logger.info("   - 修復了非ETag路徑中錯誤詳情丟失的問題")
    logger.info("   - 確保重試機制和傳統路徑都能正確捕獲錯誤")
    logger.info("   - 支持智能錯誤分類以優化源管理")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    run_tests()