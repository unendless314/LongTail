#!/usr/bin/env python3
"""
Phase 8 Smart Screening - 智能更新 RSS 抓取
處理失敗或過期的源，智能錯誤上限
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
            logging.FileHandler('logs/fetch_update.log'),
            logging.StreamHandler()
        ]
    )

def get_failed_or_stale_sources(hours_threshold=24):
    """獲取失敗或過期的源
    
    Args:
        hours_threshold: 超過多少小時算過期 (預設 24 小時)
    """
    cutoff_time = datetime.now() - timedelta(hours=hours_threshold)
    
    with sqlite3.connect('data/index.db') as conn:
        cursor = conn.execute("""
            SELECT id, title, last_success, error_count 
            FROM sources 
            WHERE active = 1 AND (
                last_success IS NULL 
                OR last_success < ?
                OR error_count > 0
            )
            ORDER BY 
                CASE WHEN last_success IS NULL THEN 0 ELSE 1 END,  -- 從未成功的優先
                last_success ASC NULLS FIRST
        """, (cutoff_time,))
        
        return cursor.fetchall()

def main():
    """主程序 - 斷點續傳抓取"""
    
    # 確保在項目根目錄執行
    os.chdir(project_root)
    
    # 確保必要目錄存在
    Path('logs').mkdir(exist_ok=True)
    setup_logging()
    
    print("🔄 Phase 8 智能更新 RSS 抓取")
    print("=" * 40)
    
    try:
        # 檢查數據庫
        if not Path('data/index.db').exists():
            print("❌ 數據庫不存在，請先執行：python3 scripts/init_database.py")
            return
        
        # 獲取需要處理的源
        failed_sources = get_failed_or_stale_sources(hours_threshold=24)
        
        if not failed_sources:
            print("✅ 所有源都是最新的，無需處理")
            return
        
        print(f"📋 發現 {len(failed_sources)} 個需要處理的源:")
        for source_id, title, last_success, error_count in failed_sources[:10]:
            status = "從未成功" if not last_success else f"上次成功: {last_success}"
            if error_count > 0:
                status += f" (錯誤: {error_count}次)"
            print(f"   • {title[:30]:<30} ({status})")
        
        if len(failed_sources) > 10:
            print(f"   ... 還有 {len(failed_sources) - 10} 個源")
        
        # 初始化 fetcher
        fetcher = RSSFetcher('data/index.db', 'data/content')
        
        # 處理失敗或過期的源
        source_ids = [source[0] for source in failed_sources]
        
        # 使用更高的錯誤容忍度進行斷點續傳
        max_errors = min(50, len(source_ids) // 4)  # 動態調整錯誤上限
        print(f"🎯 開始處理，錯誤上限: {max_errors}")
        
        stats = fetcher.fetch_from_multiple_sources(source_ids, max_errors=max_errors)
        
        # 顯示結果
        print("\n✅ 斷點續傳完成!")
        print("=" * 40)
        print(f"📈 處理統計:")
        print(f"   • 新文章: {stats['new_articles']} 篇")
        print(f"   • 更新文章: {stats['updated_articles']} 篇")
        print(f"   • 錯誤數量: {stats['errors']} 個")
        
        # 顯示剩餘待處理源
        remaining_sources = get_failed_or_stale_sources(hours_threshold=24)
        if remaining_sources:
            print(f"\n📋 仍有 {len(remaining_sources)} 個源需要處理")
            print("   可再次運行此腳本繼續處理")
        else:
            print(f"\n🎉 所有源都已處理完成！")
            
    except Exception as e:
        print(f"❌ 錯誤: {e}")
        logging.error(f"斷點續傳失敗: {e}")

if __name__ == "__main__":
    main()