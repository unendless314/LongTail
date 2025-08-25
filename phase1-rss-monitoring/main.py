#!/usr/bin/env python3
"""
RSS 監控系統 - 主抓取程序（修正版）
根據 MVP_SPEC.md 實現核心 RSS 抓取和關鍵字檢測功能
"""

import sqlite3
import feedparser
import time
import re
import logging
import socket
from datetime import datetime, timezone
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import config

# 設置全域超時
socket.setdefaulttimeout(config.RSS_TIMEOUT)

# 設置日誌
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rss_monitor.log'),
        logging.StreamHandler()
    ] if config.ENABLE_LOGGING else []
)

logger = logging.getLogger(__name__)

class RSSMonitor:
    def __init__(self):
        self.db_path = config.DB_PATH
        logger.info("🚀 RSS 監控系統啟動")
    
    def get_sources(self):
        """獲取所有 RSS 源"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, title, url FROM sources ORDER BY id')
        sources = cursor.fetchall()
        conn.close()
        return sources
    
    def fetch_feed(self, url):
        """抓取單個 RSS 源"""
        try:
            logger.debug(f"正在抓取: {url}")
            
            # 設置 User-Agent
            feedparser.USER_AGENT = config.USER_AGENT
            
            # 抓取 RSS
            feed = feedparser.parse(url)
            
            if feed.bozo:
                logger.warning(f"RSS 解析警告 {url}: {feed.bozo_exception}")
            
            return feed
            
        except Exception as e:
            logger.error(f"抓取失敗 {url}: {e}")
            return None
    
    def extract_project_name(self, title, content):
        """從標題和內容中提取項目名稱"""
        text = f"{title} {content}"
        
        for pattern in config.PROJECT_NAME_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # 清理和驗證項目名
                name = match.strip().upper()
                if (len(name) >= 2 and 
                    name not in config.EXCLUDED_WORDS and
                    not name.isdigit()):
                    return match.strip()  # 返回原始大小寫
        
        return None
    
    def detect_keywords(self, title, content):
        """檢測關鍵字並返回置信度"""
        text = f"{title} {content}".lower()
        
        matched_keywords = []
        confidence = 'low'
        
        # 檢查高置信度關鍵字 (使用動態配置)
        for keyword in config.CURRENT_HIGH_KEYWORDS:
            if keyword.lower() in text:
                matched_keywords.append(keyword)
                confidence = 'high'
        
        # 檢查中等置信度關鍵字 (使用動態配置)
        if confidence != 'high':
            for keyword in config.CURRENT_MEDIUM_KEYWORDS:
                if keyword.lower() in text:
                    matched_keywords.append(keyword)
                    confidence = 'medium'
        
        # 檢查低置信度關鍵字 (使用動態配置)
        if confidence == 'low':
            for keyword in config.CURRENT_LOW_KEYWORDS:
                if keyword.lower() in text:
                    matched_keywords.append(keyword)
        
        return matched_keywords, confidence
    
    def save_article(self, conn, source_id, entry):
        """保存文章到數據庫"""
        cursor = conn.cursor()
        
        try:
            # 準備文章數據
            title = entry.get('title', 'No Title')
            link = entry.get('link', '')
            summary = entry.get('summary', entry.get('description', ''))
            
            # 處理發布時間
            published = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6]).isoformat()
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6]).isoformat()
            
            # 插入文章
            cursor.execute('''
                INSERT OR IGNORE INTO articles 
                (source_id, title, url, content, published) 
                VALUES (?, ?, ?, ?, ?)
            ''', (source_id, title, link, summary, published))
            
            if cursor.rowcount > 0:
                article_id = cursor.lastrowid
                logger.debug(f"新文章保存: {title[:50]}...")
                
                # 檢測關鍵字 - 使用清理後的文字
                clean_content = self.clean_html_content(summary)
                
                # Debug 日誌：記錄 HTML 清洗效果（僅在 DEBUG 模式下）
                if logger.isEnabledFor(logging.DEBUG):
                    if summary and '<' in summary and len(summary) != len(clean_content):
                        logger.debug(f"HTML清洗效果 - 標題: {title[:50]}...")
                        logger.debug(f"  原始長度: {len(summary)} -> 清洗後: {len(clean_content)}")
                        logger.debug(f"  清洗後內容: {clean_content[:200]}...")
                
                matched_keywords, confidence = self.detect_keywords(title, clean_content)
                
                if matched_keywords:
                    # 提取項目名 - 也使用清理後的文字
                    project_name = self.extract_project_name(title, clean_content)
                    
                    # 保存潛在項目
                    cursor.execute('''
                        INSERT INTO potential_projects 
                        (article_id, project_name, keywords_matched, confidence) 
                        VALUES (?, ?, ?, ?)
                    ''', (article_id, project_name, ', '.join(matched_keywords), confidence))
                    
                    logger.info(f"🎯 發現潛在項目 [{confidence}]: {project_name or 'Unknown'} - {title[:50]}...")
                    
                return True
            
        except sqlite3.IntegrityError:
            logger.debug(f"文章已存在: {title[:50]}...")
        except Exception as e:
            logger.error(f"保存文章失敗: {e}")
        
        return False
    
    def update_source_check_time(self, conn, source_id):
        """更新源的最後檢查時間"""
        if config.DRY_RUN:
            return
            
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE sources SET last_checked = ? WHERE id = ?',
            (datetime.now(timezone.utc).isoformat(), source_id)
        )
        conn.commit()
    
    def clean_html_content(self, html_content):
        """清理 HTML 標籤，保留純文字內容"""
        if not html_content:
            return html_content
            
        # 如果沒有 HTML 標籤，直接返回
        if '<' not in html_content:
            return html_content
        
        try:
            # 使用 BeautifulSoup 解析 HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 移除腳本和樣式標籤
            for script in soup(["script", "style"]):
                script.decompose()
            
            # 提取純文字，使用空格分隔
            clean_text = soup.get_text(separator=' ', strip=True)
            
            # 清理多餘的空白字符
            clean_text = re.sub(r'\s+', ' ', clean_text)
            
            return clean_text.strip()
            
        except Exception as e:
            logger.warning(f"HTML 清理失敗，使用原始內容: {e}")
            return html_content
    
    def process_source(self, conn, source_id, title, url):
        """處理單個 RSS 源"""
        logger.info(f"📡 處理源: {title}")
        
        feed = self.fetch_feed(url)
        if not feed or not hasattr(feed, 'entries'):
            logger.warning(f"源無效或無文章: {url}")
            self.update_source_check_time(conn, source_id)
            return 0
        
        new_articles = 0
        entries = feed.entries[:config.MAX_ARTICLES_PER_SOURCE]
        
        for entry in entries:
            if self.save_article(conn, source_id, entry):
                new_articles += 1
        
        self.update_source_check_time(conn, source_id)
        
        if new_articles > 0:
            logger.info(f"✅ {title}: 新增 {new_articles} 篇文章")
        else:
            logger.debug(f"ℹ️  {title}: 無新文章")
        
        return new_articles
    
    def run(self):
        """運行 RSS 監控"""
        sources = self.get_sources()
        total_sources = len(sources)
        total_new_articles = 0
        processed_sources = 0
        
        logger.info(f"🎯 開始處理 {total_sources} 個 RSS 源")
        
        # 重用數據庫連接
        conn = sqlite3.connect(self.db_path)
        
        try:
            for source_id, title, url in sources:
                try:
                    new_articles = self.process_source(conn, source_id, title, url)
                    total_new_articles += new_articles
                    processed_sources += 1
                    
                    # 進度報告
                    if processed_sources % 50 == 0:
                        progress = (processed_sources / total_sources) * 100
                        logger.info(f"📊 進度: {processed_sources}/{total_sources} ({progress:.1f}%) - 新文章: {total_new_articles}")
                    
                    # 休眠避免過於頻繁請求
                    if config.SLEEP_BETWEEN_SOURCES > 0:
                        time.sleep(config.SLEEP_BETWEEN_SOURCES)
                        
                except KeyboardInterrupt:
                    logger.info("用戶中斷，正在退出...")
                    break
                except Exception as e:
                    logger.error(f"處理源時發生錯誤 {title}: {e}")
                    continue
        finally:
            # 最終統計 - 使用現有連接
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM articles')
            total_articles = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM potential_projects')
            total_projects = cursor.fetchone()[0]
            
            cursor.execute('''
                SELECT confidence, COUNT(*) 
                FROM potential_projects 
                GROUP BY confidence 
                ORDER BY 
                    CASE confidence 
                        WHEN 'high' THEN 1 
                        WHEN 'medium' THEN 2 
                        WHEN 'low' THEN 3 
                    END
            ''')
            confidence_stats = cursor.fetchall()
            
            conn.close()
            
            logger.info(f"\n🏁 抓取完成！")
            logger.info(f"📈 統計結果:")
            logger.info(f"  處理源: {processed_sources}/{total_sources}")
            logger.info(f"  總文章: {total_articles}")
            logger.info(f"  新增文章: {total_new_articles}")
            logger.info(f"  潛在項目: {total_projects}")
            
            for confidence, count in confidence_stats:
                logger.info(f"  {confidence} 置信度: {count}")

def main():
    """主函數"""
    if config.DRY_RUN:
        logger.info("🧪 DRY RUN 模式 - 不會寫入數據庫")
    
    monitor = RSSMonitor()
    monitor.run()

if __name__ == "__main__":
    main()