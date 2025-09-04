# Phase 8 API 文檔

本文檔描述各模組間的接口和主要方法調用。

## 模組架構

```
src/
├── rss_sources/         - RSS 源管理
├── storage/            - 存儲系統
├── stage1/             - Stage 1 篩選
└── stage2/             - Stage 2 分析 (待實現)
```

## RSS 源管理 (rss_sources)

### RSSFetcher
```python
from rss_sources.rss_fetcher import RSSFetcher

fetcher = RSSFetcher('data/index.db', 'data/content')

# 抓取所有啟用源
stats = fetcher.fetch_all_active_sources()
# 返回: {'new_articles': int, 'updated_articles': int, 'errors': int}

# 抓取指定源
stats = fetcher.fetch_from_source(source_id: int)

# 批次抓取
stats = fetcher.fetch_from_multiple_sources(source_ids: List[int], max_errors: int = 10)
```

### SourceManager
```python
from rss_sources.source_manager import SourceManager

manager = SourceManager('data/index.db')

# 匯入 OPML 源
count = manager.import_from_opml('raw-base/RAW.opml')

# 更新源狀態
manager.update_check_status(source_id: int, success: bool, error_msg: str = None)

# 查詢源資訊
sources = manager.get_active_sources(limit: int = None)
```

## Stage 1 篩選 (stage1)

### Stage1Filter
```python
from stage1.stage1_filter import Stage1Filter

filter = Stage1Filter()

# 單篇文章篩選
result = filter.analyze_article(article_data: Dict)
# 返回: {'result': str, 'confidence': float, 'reasoning': str}

# 批次篩選
results = filter.analyze_batch(articles: List[Dict])
```

### Stage1BatchProcessor
```python
from stage1.stage1_batch_processor import Stage1BatchProcessor

processor = Stage1BatchProcessor('data/index.db')

# 處理批次 (用戶確認模式)
stats = processor.process_pending_articles(batch_size: int = 50)

# 自動處理模式
stats = processor.auto_process_all(max_batches: int = 10)
```

## 存儲系統 (storage)

### 數據庫查詢
```python
import sqlite3

with sqlite3.connect('data/index.db') as conn:
    # 獲取未處理文章
    cursor = conn.execute("SELECT * FROM articles_index WHERE stage1_processed = 0 LIMIT 50")
    articles = cursor.fetchall()
    
    # 更新處理狀態
    conn.execute("UPDATE articles_index SET stage1_processed = 1 WHERE id = ?", (article_id,))
```

### 內容文件讀取
```python
from pathlib import Path

def read_article_content(content_path: str) -> str:
    """讀取文章內容文件"""
    full_path = Path('data') / content_path
    with open(full_path, 'r', encoding='utf-8') as f:
        return f.read()
```

## 錯誤處理

### 標準錯誤響應
```python
{
    'status': 'error',
    'error_type': 'network_error|parse_error|api_error|validation_error',
    'error_message': str,
    'article_id': int,
    'timestamp': str
}
```

### 重試機制
```python
# RSS 抓取：3次重試，指數退避
# LLM API：2次重試，固定間隔
# 內容載入：1次重試
```

## 配置參數

### RSSFetcher 配置
```python
fetcher = RSSFetcher(
    db_path='data/index.db',
    content_root='data/content',
    request_timeout=30,      # HTTP 超時
    request_delay=1,         # 請求間隔(秒)
    max_retries=3           # 重試次數
)
```

### Stage1 配置
```python
filter = Stage1Filter(
    model='claude-3-sonnet',
    max_tokens=200,          # Stage1 token 限制
    temperature=0.1,         # 低溫度保證一致性
    confidence_threshold=0.7 # 置信度閾值
)
```

## 整合使用範例

### 完整處理流程
```python
from rss_sources.rss_fetcher import RSSFetcher
from stage1.stage1_batch_processor import Stage1BatchProcessor

# 1. 抓取 RSS 文章
fetcher = RSSFetcher()
rss_stats = fetcher.fetch_all_active_sources()
print(f"新增文章: {rss_stats['new_articles']}")

# 2. 執行 Stage 1 篩選
processor = Stage1BatchProcessor('data/index.db')
filter_stats = processor.process_pending_articles(batch_size=50)
print(f"篩選完成: {filter_stats}")

# 3. 查詢篩選結果
import sqlite3
with sqlite3.connect('data/index.db') as conn:
    cursor = conn.execute("""
        SELECT COUNT(*) 
        FROM articles_index 
        WHERE stage1_processed = 1 AND stage1_result = 'relevant'
    """)
    relevant_count = cursor.fetchone()[0]
    print(f"相關文章數: {relevant_count}")
```

## 調試和監控

### 日誌配置
```python
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/phase8.log'),
        logging.StreamHandler()
    ]
)
```

### 性能監控
```python
import time
start_time = time.time()
# ... 處理邏輯 ...
processing_time = time.time() - start_time
print(f"處理時間: {processing_time:.2f} 秒")
```