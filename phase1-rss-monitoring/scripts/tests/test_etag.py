#!/usr/bin/env python3
"""
ETag條件抓取測試腳本
測試ETag優化功能的正確性和效果
"""

import sys
import os
import time
import logging
from unittest.mock import patch, Mock
import sqlite3

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from etag_utils import (
    ETagManager, 
    fetch_rss_with_etag, 
    ETagFetchResult,
    get_etag_statistics,
    print_etag_statistics
)
import config
from retry_utils import RetryConfig

# 設置測試日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_etag_manager():
    """測試ETag管理器基本功能"""
    print("🔧 測試ETag管理器...")
    
    # 使用測試數據庫
    test_db = "test_etag.db"
    
    # 創建測試數據庫
    conn = sqlite3.connect(test_db)
    conn.execute('''
        CREATE TABLE sources (
            id INTEGER PRIMARY KEY,
            title TEXT,
            url TEXT,
            etag TEXT,
            last_modified TEXT,
            fetch_status TEXT DEFAULT 'unknown',
            bytes_saved INTEGER DEFAULT 0,
            requests_saved INTEGER DEFAULT 0,
            last_checked TEXT
        )
    ''')
    
    # 插入測試數據
    conn.execute('''
        INSERT INTO sources (id, title, url) VALUES (1, 'Test RSS', 'http://test.com/rss')
    ''')
    conn.commit()
    conn.close()
    
    try:
        manager = ETagManager(test_db)
        
        # 測試獲取ETag信息（初始為空）
        info = manager.get_source_etag_info(1)
        assert info['etag'] is None, "初始ETag應為空"
        assert info['fetch_status'] == 'unknown', "初始狀態應為unknown"
        print("  ✅ 初始狀態正確")
        
        # 測試更新ETag信息
        manager.update_source_etag_info(
            source_id=1,
            etag='"abc123"',
            last_modified='Wed, 21 Oct 2015 07:28:00 GMT',
            fetch_status='success'
        )
        
        # 驗證更新
        info = manager.get_source_etag_info(1)
        assert info['etag'] == '"abc123"', "ETag更新失敗"
        assert info['fetch_status'] == 'success', "狀態更新失敗"
        print("  ✅ ETag信息更新正確")
        
        # 測試統計功能
        manager.update_source_etag_info(
            source_id=1,
            fetch_status='not_modified',
            bytes_saved=50000,
            request_saved=True
        )
        
        info = manager.get_source_etag_info(1)
        # 注意：這裡需要查詢實際的統計欄位
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        cursor.execute('SELECT bytes_saved, requests_saved FROM sources WHERE id = 1')
        stats = cursor.fetchone()
        conn.close()
        
        assert stats[0] == 50000, f"節省字節數錯誤: {stats[0]}"
        assert stats[1] == 1, f"節省請求數錯誤: {stats[1]}"
        print("  ✅ 統計功能正確")
        
        print("✅ ETag管理器測試通過\n")
        return True
        
    except Exception as e:
        print(f"❌ ETag管理器測試失敗: {e}")
        return False
    finally:
        # 清理測試數據庫
        import os
        if os.path.exists(test_db):
            os.remove(test_db)

def test_conditional_requests():
    """測試條件HTTP請求"""
    print("🌐 測試條件HTTP請求...")
    
    # 這裡我們模擬HTTP請求，因為真實網絡測試不穩定
    print("  ⚠️  使用模擬測試（避免網絡依賴）")
    
    # 模擬第一次請求（無ETag）
    class MockResponse:
        def __init__(self, status_code, headers, content):
            self.status_code = status_code
            self.headers = headers
            self.content = content
            
        def read(self):
            return self.content.encode('utf-8')
    
    # 模擬RSS內容
    rss_content = '''<?xml version="1.0"?>
    <rss version="2.0">
        <channel>
            <title>Test RSS</title>
            <item>
                <title>Test Article</title>
                <description>Test content</description>
            </item>
        </channel>
    </rss>'''
    
    with patch('urllib.request.urlopen') as mock_urlopen:
        # 模擬第一次請求 - 200 OK with ETag
        mock_response = MockResponse(200, {'ETag': '"test123"'}, rss_content)
        mock_urlopen.return_value = mock_response
        
        # 創建臨時測試數據庫
        test_db = "test_conditional.db" 
        conn = sqlite3.connect(test_db)
        conn.execute('''
            CREATE TABLE sources (
                id INTEGER PRIMARY KEY,
                title TEXT, url TEXT, etag TEXT, last_modified TEXT,
                fetch_status TEXT DEFAULT 'unknown',
                bytes_saved INTEGER DEFAULT 0,
                requests_saved INTEGER DEFAULT 0,
                last_checked TEXT
            )
        ''')
        conn.execute('INSERT INTO sources (id, title, url) VALUES (1, "Test", "http://test.com/rss")')
        conn.commit()
        conn.close()
        
        try:
            manager = ETagManager(test_db)
            
            # 第一次請求
            result = fetch_rss_with_etag(
                url="http://test.com/rss",
                source_id=1,
                retry_config=RetryConfig(max_retries=1, initial_delay=0.1),
                etag_manager=manager
            )
            
            assert result.was_modified == True, "第一次請求應該是modified"
            assert result.feed_data is not None, "第一次請求應該有feed數據"
            print("  ✅ 第一次請求正確")
            
            # 模擬第二次請求 - 304 Not Modified
            from urllib.error import HTTPError
            mock_urlopen.side_effect = HTTPError("", 304, "Not Modified", {}, None)
            
            result2 = fetch_rss_with_etag(
                url="http://test.com/rss", 
                source_id=1,
                retry_config=RetryConfig(max_retries=1, initial_delay=0.1),
                etag_manager=manager
            )
            
            assert result2.status_code == 304, "第二次請求應該是304"
            assert result2.was_modified == False, "第二次請求應該是not modified"
            assert result2.bytes_saved > 0, "第二次請求應該節省了帶寬"
            print("  ✅ 304 Not Modified處理正確")
            
            print("✅ 條件HTTP請求測試通過\n")
            return True
            
        except Exception as e:
            print(f"❌ 條件HTTP請求測試失敗: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            import os
            if os.path.exists(test_db):
                os.remove(test_db)

def test_integration_with_main():
    """測試與主程序的集成"""
    print("🔗 測試主程序集成...")
    
    try:
        # 測試RSS監控系統初始化
        import main
        monitor = main.RSSMonitor()
        
        assert hasattr(monitor, 'etag_manager'), "應該有etag_manager屬性"
        
        if config.ETAG_ENABLED:
            assert monitor.etag_manager is not None, "ETag管理器應該被初始化"
            print("  ✅ ETag管理器初始化正確")
        else:
            print("  ⚠️  ETag功能被禁用")
        
        # 測試fetch_feed方法簽名
        import inspect
        sig = inspect.signature(monitor.fetch_feed)
        assert 'source_id' in sig.parameters, "fetch_feed應該支持source_id參數"
        print("  ✅ fetch_feed方法簽名正確")
        
        print("✅ 主程序集成測試通過\n")
        return True
        
    except Exception as e:
        print(f"❌ 主程序集成測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_statistics():
    """測試統計功能"""
    print("📊 測試統計功能...")
    
    try:
        stats = get_etag_statistics()
        assert isinstance(stats, dict), "統計應該返回字典"
        
        required_keys = ['total_sources', 'etag_sources', 'etag_support_rate']
        for key in required_keys:
            assert key in stats, f"統計應該包含{key}"
        
        print("  ✅ 統計數據結構正確")
        
        # 測試打印功能（不會拋出異常）
        print_etag_statistics()
        print("  ✅ 統計打印功能正常")
        
        print("✅ 統計功能測試通過\n")
        return True
        
    except Exception as e:
        print(f"❌ 統計功能測試失敗: {e}")
        return False

def run_live_test():
    """運行少量真實RSS源的測試（可選）"""
    print("🔴 實時測試 (可選，需要網絡)...")
    
    try:
        # 測試幾個常見的技術RSS源
        test_urls = [
            "https://feeds.feedburner.com/oreilly/radar",  # O'Reilly
            "https://rss.cnn.com/rss/edition.rss",         # CNN
        ]
        
        manager = ETagManager(config.DB_PATH)
        
        for i, url in enumerate(test_urls, 1):
            print(f"  測試RSS源 {i}: {url}")
            
            try:
                result = fetch_rss_with_etag(
                    url=url,
                    source_id=9999 + i,  # 使用不會衝突的測試ID
                    retry_config=RetryConfig(max_retries=1, initial_delay=0.5),
                    etag_manager=manager
                )
                
                if result.status_code == 200:
                    print(f"    ✅ 成功獲取，ETag: {result.etag[:20] if result.etag else 'None'}...")
                elif result.status_code == 304:
                    print(f"    📦 Not Modified (節省 {result.bytes_saved} 字節)")
                else:
                    print(f"    ⚠️  狀態碼: {result.status_code}")
                    
            except Exception as e:
                print(f"    ❌ 失敗: {e}")
        
        print("✅ 實時測試完成\n")
        return True
        
    except Exception as e:
        print(f"❌ 實時測試失敗: {e}")
        return False

def main():
    """運行所有ETag測試"""
    print("🚀 開始ETag條件抓取測試...\n")
    
    tests = [
        ("ETag管理器", test_etag_manager),
        ("條件HTTP請求", test_conditional_requests), 
        ("主程序集成", test_integration_with_main),
        ("統計功能", test_statistics),
    ]
    
    passed = 0
    total = len(tests)
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {name} 測試異常: {e}")
    
    # 詢問是否運行實時測試
    if len(sys.argv) > 1 and sys.argv[1] == '--live':
        print("運行實時網絡測試...")
        run_live_test()
    
    print(f"\n📋 測試結果: {passed}/{total} 通過")
    
    if passed == total:
        print("🎉 所有ETag測試通過！條件抓取功能可正常使用。")
        return True
    else:
        print("❌ 部分測試失敗，請檢查錯誤信息")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)