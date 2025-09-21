#!/usr/bin/env python3
"""
Phase 8 Smart Screening - 資料庫初始化腳本

功能：
1. 建立 SQLite 資料庫
2. 執行 schema 建立
3. 驗證表結構
4. 初始化基礎資料
"""

import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime

class DatabaseInitializer:
    def __init__(self, db_path="data/index.db", schema_path="sql/schema.sql"):
        self.db_path = Path(db_path)
        self.schema_path = Path(schema_path)
        
        # 確保目錄存在
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def initialize(self):
        """完整資料庫初始化流程"""
        print("🚀 開始初始化 Phase 8 資料庫...")
        
        try:
            # 1. 檢查 schema 檔案
            if not self.schema_path.exists():
                raise FileNotFoundError(f"Schema 檔案不存在: {self.schema_path}")
            
            # 2. 建立資料庫連線
            print(f"📁 建立資料庫: {self.db_path}")
            with sqlite3.connect(self.db_path) as conn:
                # 啟用外鍵約束
                conn.execute("PRAGMA foreign_keys = ON")
                
                # 3. 執行 schema
                print("📋 執行資料庫 schema...")
                with open(self.schema_path, 'r', encoding='utf-8') as f:
                    schema_sql = f.read()
                
                conn.executescript(schema_sql)
                
                # 4. 驗證表結構
                print("✅ 驗證表結構...")
                self._verify_tables(conn)
                
                # 5. 初始化系統資料
                print("💾 初始化系統資料...")
                self._initialize_system_data(conn)
                
                conn.commit()
            
            # 6. 顯示資料庫資訊
            self._show_database_info()
            
            print("✅ 資料庫初始化完成!")
            
        except Exception as e:
            print(f"❌ 資料庫初始化失敗: {e}")
            sys.exit(1)
    
    def _verify_tables(self, conn):
        """驗證必要的表都已建立"""
        required_tables = [
            'sources',
            'articles_index', 
            'stage2_results',
            'processing_batches'
        ]
        
        cursor = conn.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
        """)
        
        existing_tables = [row[0] for row in cursor.fetchall()]
        
        for table in required_tables:
            if table not in existing_tables:
                raise Exception(f"必要表格遺失: {table}")
        
        print(f"   - 驗證通過: {len(existing_tables)} 個表格已建立")
    
    def _initialize_system_data(self, conn):
        """初始化系統基礎資料"""
        # 檢查是否已有系統資料
        cursor = conn.execute("SELECT COUNT(*) FROM sources WHERE id = 0")
        if cursor.fetchone()[0] > 0:
            print("   - 系統資料已存在，跳過初始化")
            return
        
        # 建立系統紀錄 (已在 schema.sql 中處理)
        print("   - 系統資料初始化完成")
    
    def _show_database_info(self):
        """顯示資料庫基本資訊"""
        print("\n📊 資料庫資訊:")
        print(f"   - 位置: {self.db_path.absolute()}")
        print(f"   - 大小: {self._get_file_size()}")
        
        with sqlite3.connect(self.db_path) as conn:
            # 表格資訊
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            tables = [row[0] for row in cursor.fetchall()]
            print(f"   - 表格數量: {len(tables)}")
            for table in tables:
                print(f"     • {table}")
            
            # 視圖資訊
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='view'
                ORDER BY name
            """)
            views = [row[0] for row in cursor.fetchall()]
            if views:
                print(f"   - 視圖數量: {len(views)}")
                for view in views:
                    print(f"     • {view}")
            
            # 索引資訊
            cursor = conn.execute("""
                SELECT COUNT(*) FROM sqlite_master 
                WHERE type='index' AND name NOT LIKE 'sqlite_%'
            """)
            index_count = cursor.fetchone()[0]
            print(f"   - 自定義索引: {index_count} 個")
    
    def _get_file_size(self):
        """取得資料庫檔案大小"""
        if not self.db_path.exists():
            return "0 B"
        
        size = self.db_path.stat().st_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

def reset_database(db_path="data/index.db"):
    """重置資料庫 (危險操作)"""
    db_file = Path(db_path)
    if db_file.exists():
        print(f"⚠️  刪除現有資料庫: {db_file}")
        db_file.unlink()
    
    initializer = DatabaseInitializer(db_path)
    initializer.initialize()

def main():
    """主程式入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Phase 8 資料庫初始化工具')
    parser.add_argument('--db-path', default='data/index.db', 
                       help='資料庫檔案路徑 (預設: data/index.db)')
    parser.add_argument('--schema-path', default='sql/schema.sql',
                       help='Schema 檔案路徑 (預設: sql/schema.sql)')
    parser.add_argument('--reset', action='store_true',
                       help='重置資料庫 (會刪除現有資料)')
    
    args = parser.parse_args()
    
    if args.reset:
        confirm = input("⚠️  確定要重置資料庫嗎？這會刪除所有現有資料 (y/N): ")
        if confirm.lower() != 'y':
            print("取消重置操作")
            return
        reset_database(args.db_path)
    else:
        initializer = DatabaseInitializer(args.db_path, args.schema_path)
        initializer.initialize()

if __name__ == "__main__":
    main()