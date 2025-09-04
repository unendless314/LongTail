#!/usr/bin/env python3
"""
Phase 8 Smart Screening - 完整 RSS 抓取
處理所有需要的源，無錯誤上限限制
"""

import sys
import os
from pathlib import Path

# 添加 src 目錄到路徑
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.append(str(project_root / "src"))

from rss_sources.rss_fetcher import RSSFetcher
import logging
import sqlite3
from datetime import datetime, timedelta

def setup_logging():
    """設置日誌"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/fetch_all.log'),
            logging.StreamHandler()
        ]
    )

def main():
    """主程序 - 無限制抓取所有源"""
    
    # 確保在項目根目錄執行
    os.chdir(project_root)
    
    # 確保必要目錄存在
    Path('logs').mkdir(exist_ok=True)
    setup_logging()
    
    print("🚀 Phase 8 完整 RSS 抓取")
    print("📋 處理所有需要的源 (無錯誤上限)")
    print("=" * 50)
    
    try:
        # 檢查數據庫
        if not Path('data/index.db').exists():
            print("❌ 數據庫不存在，請先執行：python3 scripts/init_database.py")
            return
        
        # 初始化 fetcher
        fetcher = RSSFetcher('data/index.db', 'data/content')
        
        # 獲取所有需要處理的源
        with sqlite3.connect('data/index.db') as conn:
            cursor = conn.execute("""
                SELECT id FROM sources 
                WHERE active = 1 AND (
                    last_success IS NULL 
                    OR last_success < datetime('now', '-24 hours')
                    OR error_count > 0
                )
                ORDER BY 
                    CASE WHEN last_success IS NULL THEN 0 ELSE 1 END,
                    last_success ASC NULLS FIRST
            """)
            source_ids = [row[0] for row in cursor.fetchall()]
        
        if not source_ids:
            print("✅ 所有源都是最新的，無需處理")
            return
        
        print(f"📋 將處理 {len(source_ids)} 個源")
        print(f"🔄 無錯誤上限，將嘗試處理所有源")
        print(f"⏱️  預估時間: {len(source_ids) * 3 // 60} 分鐘")
        
        # 詢問確認
        confirm = input(f"\n確定要處理 {len(source_ids)} 個源嗎? (y/N): ")
        if confirm.lower() != 'y':
            print("取消執行")
            return
        
        # 設定非常高的錯誤上限 (基本上不會達到)
        max_errors = len(source_ids)  # 錯誤上限 = 總源數，基本不會停止
        
        stats = fetcher.fetch_from_multiple_sources(source_ids, max_errors=max_errors)
        
        # 顯示結果
        print("\n✅ 無限制抓取完成!")
        print("=" * 50)
        print(f"📈 最終統計:")
        print(f"   • 新文章: {stats['new_articles']} 篇")
        print(f"   • 更新文章: {stats['updated_articles']} 篇")
        print(f"   • 錯誤數量: {stats['errors']} 個")
        print(f"   • 錯誤率: {stats['errors']/len(source_ids)*100:.1f}%")
        
        # 檢查剩餘源
        with sqlite3.connect('data/index.db') as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) FROM sources 
                WHERE active = 1 AND (
                    last_success IS NULL 
                    OR last_success < datetime('now', '-24 hours')
                    OR last_error > last_success
                )
            """)
            remaining = cursor.fetchone()[0]
        
        if remaining > 0:
            print(f"\n⚠️  仍有 {remaining} 個源未成功處理")
            print("   這些可能是永久失效的源")
        else:
            print(f"\n🎉 所有源都已成功處理！")
            
    except KeyboardInterrupt:
        print(f"\n⏹️  用戶中斷執行")
        print("   可稍後使用斷點續傳繼續處理")
    except Exception as e:
        print(f"❌ 錯誤: {e}")
        logging.error(f"無限制抓取失敗: {e}")

if __name__ == "__main__":
    main()