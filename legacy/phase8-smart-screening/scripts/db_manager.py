#!/usr/bin/env python3
"""
Phase 8 Smart Screening - 資料庫管理工具

功能：
- 查看資料庫狀態
- 簡單的資料查詢
- 資料庫清理和維護
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path="data/index.db"):
        self.db_path = Path(db_path)
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
    
    def show_status(self):
        """顯示資料庫狀態"""
        print("📊 Phase 8 資料庫狀態")
        print("=" * 50)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 處理統計
            cursor = conn.execute("SELECT * FROM v_processing_stats")
            stats = cursor.fetchone()
            
            print(f"📄 文章總數: {stats['total_articles']}")
            print(f"✅ 階段1完成: {stats['stage1_completed']}")
            print(f"🎯 階段1相關: {stats['stage1_relevant']}")
            print(f"🔍 階段2完成: {stats['stage2_completed']}")
            print(f"💎 發現項目: {stats['projects_discovered']}")
            print(f"📡 活躍RSS源: {stats['active_sources']}")
            
            # 最近批次
            print("\n📋 最近批次處理:")
            cursor = conn.execute("""
                SELECT stage, started_at, articles_processed, success_count, error_count
                FROM processing_batches 
                ORDER BY started_at DESC 
                LIMIT 5
            """)
            
            batches = cursor.fetchall()
            if batches:
                for batch in batches:
                    stage_name = f"階段{batch['stage']}"
                    success_rate = (batch['success_count'] / batch['articles_processed'] * 100) if batch['articles_processed'] > 0 else 0
                    print(f"   • {stage_name}: {batch['articles_processed']}篇 ({success_rate:.1f}% 成功)")
            else:
                print("   • 尚未執行任何批次處理")
    
    def show_recent_articles(self, limit=10):
        """顯示最近文章"""
        print(f"\n📰 最近 {limit} 篇文章:")
        print("-" * 80)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT a.title, a.published, s.title as source_title, 
                       a.stage1_result, a.stage2_processed
                FROM articles_index a
                JOIN sources s ON a.source_id = s.id
                ORDER BY a.found_at DESC
                LIMIT ?
            """, (limit,))
            
            articles = cursor.fetchall()
            if articles:
                for i, article in enumerate(articles, 1):
                    stage1_status = article['stage1_result'] or "未處理"
                    stage2_status = "✓" if article['stage2_processed'] else "✗"
                    print(f"{i:2d}. {article['title'][:60]}")
                    print(f"     來源: {article['source_title']} | 階段1: {stage1_status} | 階段2: {stage2_status}")
                    print()
            else:
                print("   • 暫無文章資料")
    
    def show_discovered_projects(self, limit=10):
        """顯示發現的項目"""
        print(f"\n💎 發現的項目 (最近 {limit} 個):")
        print("-" * 80)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT project_name, token_symbol, blockchain, launch_type,
                       extraction_confidence, created_at
                FROM stage2_results 
                WHERE project_name IS NOT NULL
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            
            projects = cursor.fetchall()
            if projects:
                for i, project in enumerate(projects, 1):
                    confidence_emoji = {"high": "🔥", "medium": "⚡", "low": "💡"}.get(project['extraction_confidence'], "❓")
                    print(f"{i:2d}. {confidence_emoji} {project['project_name']}")
                    print(f"     代幣: {project['token_symbol'] or 'N/A'} | 區塊鏈: {project['blockchain'] or 'N/A'}")
                    print(f"     類型: {project['launch_type'] or 'N/A'} | 信心度: {project['extraction_confidence']}")
                    print()
            else:
                print("   • 暫未發現任何項目")
    
    def cleanup_orphaned_files(self):
        """清理孤立檔案 (基礎版本)"""
        print("\n🧹 清理孤立檔案...")
        
        content_dir = Path("data/content")
        if not content_dir.exists():
            print("   • 內容目錄不存在，無需清理")
            return
        
        with sqlite3.connect(self.db_path) as conn:
            # 獲取資料庫中記錄的檔案路徑
            cursor = conn.execute("SELECT content_file_path FROM articles_index WHERE content_file_path IS NOT NULL")
            db_files = {row[0] for row in cursor.fetchall()}
            
            cursor = conn.execute("SELECT backup_file_path FROM stage2_results WHERE backup_file_path IS NOT NULL")
            db_files.update({row[0] for row in cursor.fetchall()})
        
        # 掃描實際檔案
        orphaned_count = 0
        for file_path in content_dir.rglob("*"):
            if file_path.is_file():
                relative_path = str(file_path.relative_to(Path.cwd()))
                if relative_path not in db_files:
                    print(f"   • 發現孤立檔案: {relative_path}")
                    orphaned_count += 1
        
        print(f"   • 共發現 {orphaned_count} 個孤立檔案")
        if orphaned_count > 0:
            print("   • 提示: 請手動確認後刪除孤立檔案")
    
    def export_summary(self, output_file="temp/database_summary.json"):
        """匯出資料庫摘要"""
        print(f"\n📤 匯出資料庫摘要到 {output_file}...")
        
        summary = {}
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 基本統計
            cursor = conn.execute("SELECT * FROM v_processing_stats")
            summary['basic_stats'] = dict(cursor.fetchone())
            
            # RSS 源統計
            cursor = conn.execute("""
                SELECT category, COUNT(*) as count
                FROM sources 
                WHERE active = TRUE
                GROUP BY category
            """)
            summary['rss_sources'] = {row['category']: row['count'] for row in cursor.fetchall()}
            
            # 項目統計
            cursor = conn.execute("""
                SELECT 
                    launch_type,
                    extraction_confidence,
                    COUNT(*) as count
                FROM stage2_results
                WHERE project_name IS NOT NULL
                GROUP BY launch_type, extraction_confidence
            """)
            
            project_stats = {}
            for row in cursor.fetchall():
                launch_type = row['launch_type'] or 'Unknown'
                confidence = row['extraction_confidence'] or 'Unknown'
                key = f"{launch_type}_{confidence}"
                project_stats[key] = row['count']
            
            summary['project_stats'] = project_stats
            summary['generated_at'] = datetime.now().isoformat()
        
        # 儲存摘要
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        print(f"   • 摘要已儲存: {output_file}")

def main():
    """主程式"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Phase 8 資料庫管理工具')
    parser.add_argument('--db-path', default='data/index.db', help='資料庫路徑')
    parser.add_argument('--action', choices=['status', 'articles', 'projects', 'cleanup', 'export'],
                       default='status', help='執行動作')
    parser.add_argument('--limit', type=int, default=10, help='顯示數量限制')
    
    args = parser.parse_args()
    
    try:
        manager = DatabaseManager(args.db_path)
        
        if args.action == 'status':
            manager.show_status()
        elif args.action == 'articles':
            manager.show_recent_articles(args.limit)
        elif args.action == 'projects':
            manager.show_discovered_projects(args.limit)
        elif args.action == 'cleanup':
            manager.cleanup_orphaned_files()
        elif args.action == 'export':
            manager.export_summary()
            
    except Exception as e:
        print(f"❌ 錯誤: {e}")

if __name__ == "__main__":
    main()