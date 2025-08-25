#!/usr/bin/env python3
"""
RSS 監控系統 - 數據庫初始化腳本
根據 MVP_SPEC.md 創建 SQLite 數據庫和導入 OPML 源
"""

import sqlite3
import os
import xml.etree.ElementTree as ET
from datetime import datetime
import config

# 使用統一配置
DB_PATH = config.DB_PATH
OPML_PATH = "RAW.opml"

def create_database():
    """創建數據庫目錄和表結構"""
    # 確保 data 目錄存在
    os.makedirs("data", exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 創建 sources 表 - RSS 源管理
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            last_checked TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 創建 articles 表 - 文章存儲
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            content TEXT,
            published TIMESTAMP,
            found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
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
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_projects_confidence ON potential_projects(confidence)')
    
    conn.commit()
    conn.close()
    print(f"✅ 數據庫已創建: {DB_PATH}")

def import_opml():
    """從 RAW.opml 導入 RSS 源到數據庫"""
    if not os.path.exists(OPML_PATH):
        print(f"❌ OPML 文件不存在: {OPML_PATH}")
        return
    
    try:
        tree = ET.parse(OPML_PATH)
        root = tree.getroot()
        
        conn = sqlite3.connect(DB_PATH)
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

def show_stats():
    """顯示數據庫統計信息"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 統計源數量
    cursor.execute('SELECT COUNT(*) FROM sources')
    source_count = cursor.fetchone()[0]
    
    # 統計文章數量
    cursor.execute('SELECT COUNT(*) FROM articles')
    article_count = cursor.fetchone()[0]
    
    # 統計項目數量
    cursor.execute('SELECT COUNT(*) FROM potential_projects')
    project_count = cursor.fetchone()[0]
    
    conn.close()
    
    print(f"\n📊 數據庫統計:")
    print(f"  RSS 源: {source_count}")
    print(f"  文章: {article_count}")
    print(f"  潛在項目: {project_count}")

def main():
    """主函數 - 初始化數據庫並導入 OPML"""
    print("🚀 初始化 RSS 監控系統數據庫...")
    
    # 創建數據庫和表結構
    create_database()
    
    # 導入 OPML 源
    import_opml()
    
    # 顯示統計信息
    show_stats()
    
    print("\n✨ 數據庫初始化完成！")
    print(f"下一步: python3 main.py  # 開始抓取 RSS")

if __name__ == "__main__":
    main()