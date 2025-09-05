# RSS 資料源模組

## 模組職責
負責解析 RAW.opml 檔案，管理 600+ Web3 RSS 源，提供統一的 RSS 抓取接口。

## 核心功能

### 1. OPML 解析器

**基於 raw-base/RAW.opml**
```python
import xml.etree.ElementTree as ET
from typing import List, Dict

class OPMLParser:
    def __init__(self, opml_path: str = "raw-base/RAW.opml"):
        self.opml_path = opml_path
    
    def parse_opml(self) -> List[Dict]:
        """解析 RAW.opml，返回 RSS 源清單"""
        tree = ET.parse(self.opml_path)
        sources = []
        
        for outline in tree.findall('.//outline[@type="rss"]'):
            # 獲取分類 (父節點的 title)
            parent = outline.getparent()
            category = parent.get('title', 'Uncategorized') if parent is not None else 'Uncategorized'
            
            source = {
                'title': outline.get('title', ''),
                'xml_url': outline.get('xmlUrl', ''),
                'html_url': outline.get('htmlUrl', ''),
                'category': category,
                'description': outline.get('description', '')
            }
            
            # 驗證必要欄位
            if source['xml_url'] and source['title']:
                sources.append(source)
        
        return sources
    
    def get_categories(self) -> List[str]:
        """獲取所有分類清單"""
        tree = ET.parse(self.opml_path)
        categories = []
        
        for outline in tree.findall('.//outline[outline[@type="rss"]]'):
            category = outline.get('title', 'Uncategorized')
            if category not in categories:
                categories.append(category)
        
        return categories
```

### 2. RSS 源管理器

```python
import sqlite3
from datetime import datetime
from typing import Optional

class RSSSourceManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.parser = OPMLParser()
    
    def import_sources_from_opml(self) -> int:
        """從 OPML 匯入 RSS 源到資料庫"""
        sources = self.parser.parse_opml()
        imported_count = 0
        
        with sqlite3.connect(self.db_path) as conn:
            for source in sources:
                try:
                    conn.execute("""
                        INSERT OR IGNORE INTO sources 
                        (title, xml_url, html_url, category) 
                        VALUES (?, ?, ?, ?)
                    """, (
                        source['title'], 
                        source['xml_url'],
                        source['html_url'], 
                        source['category']
                    ))
                    if conn.total_changes > 0:
                        imported_count += 1
                except sqlite3.Error as e:
                    print(f"匯入源失敗: {source['title']} - {e}")
        
        return imported_count
    
    def get_active_sources(self, category: Optional[str] = None) -> List[Dict]:
        """獲取啟用的 RSS 源"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            if category:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE active = TRUE AND category = ?
                    ORDER BY title
                """, (category,))
            else:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE active = TRUE 
                    ORDER BY category, title
                """)
            
            return [dict(row) for row in cursor.fetchall()]
    
    def update_check_time(self, source_id: int):
        """更新源的最後檢查時間"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE sources 
                SET last_checked = CURRENT_TIMESTAMP 
                WHERE id = ?
            """, (source_id,))
    
    def disable_source(self, source_id: int, reason: str = ""):
        """禁用問題源"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE sources 
                SET active = FALSE 
                WHERE id = ?
            """, (source_id,))
            
            # 記錄禁用原因 (可選)
            if reason:
                print(f"源 {source_id} 已禁用: {reason}")
```

### 3. RSS 抓取器

```python
import feedparser
import hashlib
from datetime import datetime
from typing import Optional, Tuple

class RSSFetcher:
    def __init__(self, user_agent: str = "Phase8-SmartScreening/1.0"):
        self.user_agent = user_agent
        feedparser.USER_AGENT = user_agent
    
    def fetch_feed(self, xml_url: str, etag: Optional[str] = None) -> Tuple[feedparser.FeedParserDict, bool]:
        """
        抓取 RSS feed，支援 ETag 條件請求
        
        Returns:
            (feed_data, is_modified): feed 資料和是否有更新
        """
        headers = {}
        if etag:
            headers['If-None-Match'] = etag
        
        try:
            feed = feedparser.parse(xml_url, etag=etag)
            
            # 檢查是否有更新
            is_modified = feed.status != 304 if hasattr(feed, 'status') else True
            
            return feed, is_modified
            
        except Exception as e:
            print(f"抓取 RSS 失敗 {xml_url}: {e}")
            # 返回空 feed 和 False
            empty_feed = feedparser.FeedParserDict()
            return empty_feed, False
    
    def extract_article_data(self, entry: feedparser.FeedParserDict, source_id: int) -> Dict:
        """從 RSS entry 提取文章資料"""
        # 提取發布時間
        published = None
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            published = datetime(*entry.published_parsed[:6])
        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            published = datetime(*entry.updated_parsed[:6])
        
        # 提取內容 (優先 content，其次 summary)
        content = ""
        if hasattr(entry, 'content') and entry.content:
            content = entry.content[0].value
        elif hasattr(entry, 'summary'):
            content = entry.summary
        
        # 提取 lead (RSS description)
        lead = ""
        if hasattr(entry, 'description'):
            lead = entry.description[:200]  # 限制長度
        elif hasattr(entry, 'summary'):
            lead = entry.summary[:200]
        
        # 生成內容 hash
        content_hash = hashlib.sha256(
            (entry.title + entry.link + content).encode('utf-8')
        ).hexdigest()
        
        return {
            'source_id': source_id,
            'title': entry.title,
            'url': entry.link,
            'content': content,
            'lead': lead,
            'published': published,
            'guid': getattr(entry, 'guid', entry.link),
            'content_hash': content_hash,
            'content_size': len(content.encode('utf-8'))
        }
```

## 使用範例

### 初始化和匯入源
```python
# 1. 初始化管理器
source_manager = RSSSourceManager("data/index.db")

# 2. 從 OPML 匯入源
imported_count = source_manager.import_sources_from_opml()
print(f"匯入 {imported_count} 個 RSS 源")

# 3. 查看分類
parser = OPMLParser()
categories = parser.get_categories()
print(f"RSS 源分類: {categories}")
```

### 抓取 RSS 內容
```python
# 1. 初始化抓取器
fetcher = RSSFetcher()

# 2. 獲取要處理的源
sources = source_manager.get_active_sources(category="01. Project Updates")

# 3. 批次抓取
for source in sources:
    feed, is_modified = fetcher.fetch_feed(source['xml_url'])
    
    if is_modified and feed.entries:
        print(f"源 {source['title']} 有 {len(feed.entries)} 篇新文章")
        
        # 處理每篇文章
        for entry in feed.entries:
            article_data = fetcher.extract_article_data(entry, source['id'])
            # 傳遞給儲存模組處理...
            
    # 更新檢查時間
    source_manager.update_check_time(source['id'])
```

## 錯誤處理

### 常見錯誤和處理策略
```python
class RSSError(Exception):
    pass

def handle_rss_errors(source_id: int, xml_url: str, error: Exception):
    """統一的 RSS 錯誤處理"""
    error_types = {
        'timeout': "請求超時",
        'connection': "連接失敗",
        'parse': "解析錯誤",
        'invalid': "無效的 RSS 格式"
    }
    
    if "timeout" in str(error).lower():
        error_type = "timeout"
    elif "connection" in str(error).lower():
        error_type = "connection"
    elif "parse" in str(error).lower():
        error_type = "parse"
    else:
        error_type = "invalid"
    
    print(f"RSS 錯誤 [{error_type}] 源 {source_id}: {error}")
    
    # 連續錯誤超過閾值則禁用源
    error_count = get_source_error_count(source_id)
    if error_count >= 5:
        source_manager.disable_source(source_id, f"連續錯誤 {error_count} 次")
```

## 模組結構

```
src/rss_sources/
├── __init__.py              # 模組初始化
├── opml_parser.py          # OPML 解析器 (新增)
├── source_manager.py       # RSS 源管理器 (重構)
└── rss_fetcher.py          # RSS 抓取器
```

## 配置選項

RSS 源模組現在從統一配置系統讀取參數 (config.py)：

```python
# 透過 utils.config_loader 載入配置
RSS_CONFIG = {
    # 抓取設定
    'USER_AGENT': "Phase8-SmartScreening/1.0",
    'REQUEST_TIMEOUT': 30,
    'MAX_RETRIES': 3,
    'RETRY_DELAY': 5,
    
    # 內容限制
    'MAX_CONTENT_LENGTH': 50000,  # 50KB
    'LEAD_LENGTH_LIMIT': 200,
    
    # 錯誤處理
    'MAX_ERRORS_BEFORE_DISABLE': 10,  # 提高閾值
    'ERROR_RESET_DAYS': 7,
    'AUTO_CLEANUP_ENABLED': True,     # 新增
    
    # 批次處理
    'CONCURRENT_FETCHES': 3,
    'BATCH_SIZE': 10
}
```

---
**相關模組：** [02-STORAGE.md](02-STORAGE.md) (接收抓取的文章資料)