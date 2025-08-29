#!/usr/bin/env python3
"""
爬蟲功能驗證工具（簡化版）

不依賴 aiohttp 和 crawl4ai，僅驗證核心邏輯和模組結構
"""

import sys
from pathlib import Path

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

def test_imports():
    """測試模組導入"""
    print("🧪 測試模組導入...")
    
    try:
        from core.models import Article
        print("✅ core.models.Article")
    except Exception as e:
        print(f"❌ core.models.Article: {e}")
    
    try:
        from utils.rate_limiter import RateLimiter
        print("✅ utils.rate_limiter.RateLimiter")
    except Exception as e:
        print(f"❌ utils.rate_limiter.RateLimiter: {e}")
    
    try:
        # 跳過 robots_checker 因為它需要 aiohttp
        print("⏭️ utils.robots_checker (skipped - needs aiohttp)")
    except Exception as e:
        print(f"❌ utils.robots_checker: {e}")
    
    try:
        from crawler.crawl4ai_crawler import CrawlResult, CrawlerConfig
        print("✅ crawler.crawl4ai_crawler.CrawlResult, CrawlerConfig")
    except Exception as e:
        print(f"❌ crawler.crawl4ai_crawler: {e}")

def test_basic_structures():
    """測試基本資料結構"""
    print("\n🧪 測試基本資料結構...")
    
    try:
        from crawler.crawl4ai_crawler import CrawlResult, CrawlerConfig
        
        # 測試 CrawlerConfig
        config = CrawlerConfig(
            timeout_seconds=30,
            max_content_length=50000
        )
        print(f"✅ CrawlerConfig: timeout={config.timeout_seconds}s, max_length={config.max_content_length}")
        
        # 測試 CrawlResult
        result = CrawlResult(
            url="https://example.com",
            success=True,
            content="Test content",
            title="Test Title"
        )
        print(f"✅ CrawlResult: {result.url}, success={result.success}")
        
        # 測試 to_dict 方法
        result_dict = result.to_dict()
        assert 'url' in result_dict
        assert result_dict['success'] == True
        print("✅ CrawlResult.to_dict() 正常工作")
        
    except Exception as e:
        print(f"❌ 基本資料結構測試失敗: {e}")

def test_rate_limiter():
    """測試速率限制器（同步版本）"""
    print("\n🧪 測試速率限制器...")
    
    try:
        from utils.rate_limiter import RateLimiter
        import time
        
        # 創建快速限制器用於測試
        limiter = RateLimiter(requests_per_second=10.0)  # 很快，幾乎不會等待
        print(f"✅ RateLimiter created: {limiter.requests_per_second} req/sec")
        
        # 測試統計
        stats = limiter.get_stats()
        print(f"✅ 統計功能正常: {len(stats)} 個域名")
        
        # 測試域名提取
        domain1 = limiter._get_domain("https://example.com/path")
        domain2 = limiter._get_domain("https://test.com")
        assert domain1 == "example.com"
        assert domain2 == "test.com"
        print("✅ 域名提取功能正常")
        
        print("✅ RateLimiter 基本功能測試通過")
        
    except Exception as e:
        print(f"❌ 速率限制器測試失敗: {e}")

def main():
    print("🕷️ 爬蟲模組功能驗證（簡化版）")
    print("=" * 50)
    
    test_imports()
    test_basic_structures() 
    test_rate_limiter()
    
    print("\n🎯 核心模組結構驗證完成")
    print("💡 下一步：安裝 aiohttp 和相關依賴以進行完整測試")

if __name__ == "__main__":
    main()