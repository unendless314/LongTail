#!/usr/bin/env python3
"""
RSS 監控系統 - 數據庫初始化腳本
根據 MVP_SPEC.md 創建 SQLite 數據庫和導入 OPML 源
"""

import sqlite3
import os
from datetime import datetime
import xml.etree.ElementTree as ET
import config

# 使用統一配置
DB_PATH = config.DB_PATH
OPML_PATH = "RAW.opml"

def create_database():
    """創建數據庫目錄和表結構（包含完整的ETag和去重支援）"""
    # 確保 data 目錄存在
    os.makedirs("data", exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()
    
    # 創建 sources 表 - RSS 源管理（包含ETag欄位）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            last_checked TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            -- ETag條件請求支援欄位
            etag TEXT,
            last_modified TEXT,
            fetch_status TEXT DEFAULT 'unknown',
            last_response_bytes INTEGER DEFAULT 0,
            bytes_saved INTEGER DEFAULT 0,
            requests_saved INTEGER DEFAULT 0
        )
    ''')
    
    # 創建 articles 表 - 文章存儲（包含去重欄位）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            content TEXT,
            published TIMESTAMP,
            found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            guid TEXT,
            content_hash TEXT,
            title_length INTEGER,
            content_length INTEGER,
            FOREIGN KEY (source_id) REFERENCES sources(id)
        )
    ''')
    
    # 創建 potential_projects 表 - 潛在項目檢測結果
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS potential_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id INTEGER NOT NULL,
            project_name TEXT,
            keywords_matched TEXT NOT NULL,
            confidence TEXT CHECK(confidence IN ('high', 'medium', 'low')) NOT NULL,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (article_id) REFERENCES articles(id)
        )
    ''')
    
    # 創建索引提升查詢性能
    # 基礎索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_source_id ON articles(source_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_confidence ON potential_projects(confidence)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_detected_at ON potential_projects(detected_at DESC)')
    
    # ETag相關索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_etag ON sources(etag)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_fetch_status ON sources(fetch_status)')
    
    # 去重相關索引
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_guid ON articles(guid)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_content_hash ON articles(content_hash)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_length_check ON articles(title_length, content_length)')
    
    conn.commit()
    conn.close()
    print(f"✅ 數據庫已創建: {DB_PATH}")
    print("🆕 包含完整的ETag和去重支援")

def import_opml():
    """從 RAW.opml 導入 RSS 源到數據庫"""
    if not os.path.exists(OPML_PATH):
        print(f"❌ OPML 文件不存在: {OPML_PATH}")
        return
    
    try:
        tree = ET.parse(OPML_PATH)
        root = tree.getroot()
        
        conn = sqlite3.connect(DB_PATH)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        
        imported_count = 0
        
        # 遞歸處理 OPML outline 元素
        def process_outline(element, category=""):
            nonlocal imported_count
            
            for outline in element.findall('outline'):
                # 如果有 xmlUrl，這是一個 RSS 源
                xml_url = outline.get('xmlUrl')
                if xml_url:
                    title = outline.get('title') or outline.get('text', 'Unknown')
                    
                    try:
                        cursor.execute(
                            'INSERT OR IGNORE INTO sources (title, url) VALUES (?, ?)',
                            (title, xml_url)
                        )
                        if cursor.rowcount > 0:
                            imported_count += 1
                    except sqlite3.Error as e:
                        print(f"警告: 導入源失敗 {title}: {e}")
                
                # 遞歸處理子分類
                process_outline(outline, category)
        
        # 從 body 開始處理
        body = root.find('.//body')
        if body is not None:
            process_outline(body)
        
        conn.commit()
        conn.close()
        
        print(f"✅ 已導入 {imported_count} 個 RSS 源")
        
    except ET.ParseError as e:
        print(f"❌ OPML 解析錯誤: {e}")
    except Exception as e:
        print(f"❌ 導入失敗: {e}")

def migrate_existing_database():
    """為現有數據庫添加缺失的欄位"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()
    
    migrations_applied = []
    
    try:
        # 檢查是否存在sources表，如果不存在則創建完整結構
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sources'")
        if not cursor.fetchone():
            print("🔄 數據庫為空，創建完整表結構...")
            conn.close()
            create_database()
            return
        
        # 檢查是否缺少其他關鍵表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='potential_projects'")
        if not cursor.fetchone():
            print("🔄 創建缺失的 potential_projects 表...")
            cursor.execute('''
                CREATE TABLE potential_projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    article_id INTEGER NOT NULL,
                    project_name TEXT,
                    keywords_matched TEXT NOT NULL,
                    confidence TEXT CHECK(confidence IN ('high', 'medium', 'low')) NOT NULL,
                    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (article_id) REFERENCES articles(id)
                )
            ''')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_confidence ON potential_projects(confidence)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_detected_at ON potential_projects(detected_at DESC)')
            migrations_applied.append('table.potential_projects')
        
        # 檢查sources表的欄位
        cursor.execute("PRAGMA table_info(sources)")
        source_columns = [column[1] for column in cursor.fetchall()]
        
        # 添加ETag相關欄位
        etag_fields = ['etag', 'last_modified', 'fetch_status', 'last_response_bytes', 'bytes_saved', 'requests_saved']
        for field in etag_fields:
            if field not in source_columns:
                if field in ['bytes_saved', 'requests_saved', 'last_response_bytes']:
                    cursor.execute(f'ALTER TABLE sources ADD COLUMN {field} INTEGER DEFAULT 0')
                elif field == 'fetch_status':
                    cursor.execute(f'ALTER TABLE sources ADD COLUMN {field} TEXT DEFAULT "unknown"')
                else:
                    cursor.execute(f'ALTER TABLE sources ADD COLUMN {field} TEXT')
                migrations_applied.append(f'sources.{field}')
        
        # 檢查articles表的欄位
        cursor.execute("PRAGMA table_info(articles)")
        article_columns = [column[1] for column in cursor.fetchall()]
        
        # 添加去重相關欄位
        dedup_fields = ['guid', 'content_hash', 'title_length', 'content_length']
        for field in dedup_fields:
            if field not in article_columns:
                if field in ['title_length', 'content_length']:
                    cursor.execute(f'ALTER TABLE articles ADD COLUMN {field} INTEGER')
                else:
                    cursor.execute(f'ALTER TABLE articles ADD COLUMN {field} TEXT')
                migrations_applied.append(f'articles.{field}')
        
        # 添加缺失的索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_etag ON sources(etag)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sources_fetch_status ON sources(fetch_status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_guid ON articles(guid)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_content_hash ON articles(content_hash)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_length_check ON articles(title_length, content_length)')
        
        conn.commit()
        
        if migrations_applied:
            print(f"🔄 已應用數據庫遷移: {', '.join(migrations_applied)}")
        else:
            print("✅ 數據庫結構已是最新版本")
    
    except Exception as e:
        print(f"❌ 數據庫遷移失敗: {e}")
        conn.rollback()
    finally:
        conn.close()

def show_stats():
    """顯示數據庫統計信息"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA foreign_keys = ON')
    cursor = conn.cursor()
    
    try:
        # 統計源數量
        cursor.execute('SELECT COUNT(*) FROM sources')
        source_count = cursor.fetchone()[0]
        
        # 統計文章數量 
        try:
            cursor.execute('SELECT COUNT(*) FROM articles')
            article_count = cursor.fetchone()[0]
        except sqlite3.OperationalError:
            article_count = 0
        
        # 統計項目數量
        try:
            cursor.execute('SELECT COUNT(*) FROM potential_projects')
            project_count = cursor.fetchone()[0]
        except sqlite3.OperationalError:
            project_count = 0
        
        print(f"\n📊 數據庫統計:")
        print(f"  RSS 源: {source_count}")
        print(f"  文章: {article_count}")
        print(f"  潛在項目: {project_count}")
        
    except sqlite3.OperationalError as e:
        print(f"⚠️ 無法獲取完整統計信息: {e}")
    finally:
        conn.close()

def main():
    """主函數 - 初始化數據庫並導入 OPML"""
    print("🚀 初始化 RSS 監控系統數據庫...")
    
    # 檢查數據庫是否已存在
    db_exists = os.path.exists(DB_PATH)
    
    if db_exists:
        print(f"📁 發現現有數據庫: {DB_PATH}")
        # 對現有數據庫應用遷移
        migrate_existing_database()
    else:
        # 創建全新數據庫和表結構
        create_database()
        
        # 導入 OPML 源
        import_opml()
    
    # 顯示統計信息
    show_stats()
    
    print("\n✨ 數據庫初始化完成！")
    print("🆕 ETag條件抓取和內容去重功能已啟用")
    print(f"下一步: python3 main.py  # 開始抓取 RSS")

if __name__ == "__main__":
    main()
