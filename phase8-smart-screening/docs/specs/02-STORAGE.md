# 內容儲存模組

## 模組職責
實現索引儲存分離架構，將文章內容存放到檔案系統，在 SQLite 中只保留索引和元資料。

## 核心設計

### 1. 儲存架構
```
索引儲存分離：
├── SQLite (articles_index 表) → 索引、元資料、處理狀態
└── 檔案系統 (data/content/) → 完整文章內容
```

### 2. 檔案路徑策略
```
data/content/
├── 2024/
│   ├── 09/
│   │   ├── article_a1b2c3d4.txt    # 純文字內容
│   │   ├── article_e5f6g7h8.html   # HTML 內容
│   │   └── article_i9j0k1l2.json   # 結構化內容
│   └── 10/
└── 2025/
```

**路徑生成規則：**
- 年月目錄：`{年}/{月}`
- 檔名格式：`article_{hash前8位}.{副檔名}`
- Hash 來源：`sha256(title + url + content)`

## 核心類別

### 1. 內容儲存管理器

```python
import os
import hashlib
import sqlite3
import json
from datetime import datetime
from typing import Dict, Optional, Tuple
from pathlib import Path

class ContentStorage:
    def __init__(self, db_path: str, content_root: str = "data/content"):
        self.db_path = db_path
        self.content_root = Path(content_root)
        self._ensure_directories()
    
    def _ensure_directories(self):
        """確保內容目錄結構存在"""
        self.content_root.mkdir(parents=True, exist_ok=True)
    
    def save_article(self, article_data: Dict) -> Tuple[int, str]:
        """
        儲存文章，返回 (article_id, content_file_path)
        """
        # 1. 生成檔案路徑
        content_path = self._generate_file_path(article_data)
        
        # 2. 儲存內容到檔案系統
        full_path = self.content_root / content_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._save_content_file(full_path, article_data['content'])
        
        # 3. 儲存索引到 SQLite
        article_id = self._save_index_record(article_data, content_path)
        
        return article_id, content_path
    
    def _generate_file_path(self, article_data: Dict) -> str:
        """生成檔案相對路徑"""
        # 從發布時間提取年月
        published = article_data.get('published')
        if published:
            year_month = published.strftime('%Y/%m')
        else:
            # 使用當前時間
            year_month = datetime.now().strftime('%Y/%m')
        
        # 生成檔案名
        content_hash = article_data['content_hash']
        hash_prefix = content_hash[:8]
        
        # 根據內容判斷副檔名
        content = article_data['content']
        if '<html>' in content.lower() or '<!doctype' in content.lower():
            extension = 'html'
        elif content.startswith('{') or content.startswith('['):
            extension = 'json'
        else:
            extension = 'txt'
        
        return f"{year_month}/article_{hash_prefix}.{extension}"
    
    def _save_content_file(self, file_path: Path, content: str):
        """儲存內容到檔案"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            raise StorageError(f"儲存內容檔案失敗: {e}")
    
    def _save_index_record(self, article_data: Dict, content_path: str) -> int:
        """儲存索引記錄，返回 article_id"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO articles_index 
                (source_id, title, url, lead, published, 
                 content_file_path, content_hash, content_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                article_data['source_id'],
                article_data['title'],
                article_data['url'],
                article_data.get('lead', ''),
                article_data.get('published'),
                content_path,
                article_data['content_hash'],
                article_data['content_size']
            ))
            
            # 獲取插入的 article_id
            if cursor.rowcount > 0:
                return cursor.lastrowid
            else:
                # 如果是重複文章，獲取既有的 ID
                cursor = conn.execute("""
                    SELECT id FROM articles_index WHERE content_hash = ?
                """, (article_data['content_hash'],))
                result = cursor.fetchone()
                return result[0] if result else None
```

### 2. 內容載入器

```python
class ContentLoader:
    def __init__(self, content_root: str = "data/content"):
        self.content_root = Path(content_root)
    
    def load_article_content(self, content_file_path: str) -> str:
        """從檔案系統載入文章完整內容"""
        full_path = self.content_root / content_file_path
        
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            raise ContentNotFoundError(f"內容檔案不存在: {content_file_path}")
        except Exception as e:
            raise ContentLoadError(f"載入內容失敗: {e}")
    
    def load_article_by_id(self, db_path: str, article_id: int) -> str:
        """根據 article_id 載入內容"""
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT content_file_path FROM articles_index WHERE id = ?
            """, (article_id,))
            
            result = cursor.fetchone()
            if not result:
                raise ArticleNotFoundError(f"文章不存在: ID {article_id}")
            
            return self.load_article_content(result['content_file_path'])
    
    def batch_load_contents(self, content_paths: List[str]) -> Dict[str, str]:
        """批次載入多個內容檔案"""
        results = {}
        for path in content_paths:
            try:
                results[path] = self.load_article_content(path)
            except Exception as e:
                results[path] = None  # 載入失敗
                print(f"載入失敗 {path}: {e}")
        
        return results
```

### 3. 儲存管理工具

```python
class StorageManager:
    def __init__(self, db_path: str, content_root: str = "data/content"):
        self.storage = ContentStorage(db_path, content_root)
        self.loader = ContentLoader(content_root)
        self.db_path = db_path
    
    def get_storage_stats(self) -> Dict:
        """獲取儲存統計資訊"""
        with sqlite3.connect(self.db_path) as conn:
            # 文章數量統計
            cursor = conn.execute("SELECT COUNT(*) FROM articles_index")
            total_articles = cursor.fetchone()[0]
            
            # 內容大小統計
            cursor = conn.execute("""
                SELECT 
                    SUM(content_size) as total_size,
                    AVG(content_size) as avg_size,
                    MAX(content_size) as max_size
                FROM articles_index
            """)
            size_stats = cursor.fetchone()
            
            # 處理狀態統計
            cursor = conn.execute("""
                SELECT 
                    stage1_processed,
                    COUNT(*) as count
                FROM articles_index 
                GROUP BY stage1_processed
            """)
            processing_stats = {row[0]: row[1] for row in cursor.fetchall()}
        
        # 檔案系統統計
        content_dir_size = self._get_directory_size(self.storage.content_root)
        
        return {
            'total_articles': total_articles,
            'content_size_bytes': size_stats[0] or 0,
            'avg_content_size': size_stats[1] or 0,
            'max_content_size': size_stats[2] or 0,
            'directory_size_bytes': content_dir_size,
            'stage1_processed': processing_stats.get(1, 0),
            'stage1_pending': processing_stats.get(0, 0)
        }
    
    def _get_directory_size(self, path: Path) -> int:
        """計算目錄總大小"""
        total = 0
        for file_path in path.rglob('*'):
            if file_path.is_file():
                total += file_path.stat().st_size
        return total
    
    def cleanup_orphaned_files(self) -> int:
        """清理沒有索引記錄的孤立檔案"""
        with sqlite3.connect(self.db_path) as conn:
            # 獲取資料庫中所有的檔案路徑
            cursor = conn.execute("SELECT content_file_path FROM articles_index")
            db_paths = {row[0] for row in cursor.fetchall()}
        
        # 掃描檔案系統
        deleted_count = 0
        for file_path in self.storage.content_root.rglob('article_*'):
            if file_path.is_file():
                rel_path = str(file_path.relative_to(self.storage.content_root))
                if rel_path not in db_paths:
                    file_path.unlink()  # 刪除孤立檔案
                    deleted_count += 1
        
        return deleted_count
    
    def validate_integrity(self) -> Dict:
        """驗證儲存完整性"""
        issues = {
            'missing_files': [],
            'hash_mismatches': [],
            'corrupted_files': []
        }
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT id, content_file_path, content_hash, title 
                FROM articles_index
            """)
            
            for row in cursor.fetchall():
                file_path = self.storage.content_root / row['content_file_path']
                
                # 檢查檔案存在
                if not file_path.exists():
                    issues['missing_files'].append({
                        'id': row['id'],
                        'path': row['content_file_path'],
                        'title': row['title']
                    })
                    continue
                
                # 檢查內容 hash (抽樣檢查)
                try:
                    content = self.loader.load_article_content(row['content_file_path'])
                    # 簡化 hash 檢查 (實際可能需要重建完整 hash)
                    if len(content) == 0:
                        issues['corrupted_files'].append({
                            'id': row['id'],
                            'path': row['content_file_path'],
                            'title': row['title']
                        })
                except Exception:
                    issues['corrupted_files'].append({
                        'id': row['id'],
                        'path': row['content_file_path'],
                        'title': row['title']
                    })
        
        return issues
```

## 錯誤處理

### 自定義異常
```python
class StorageError(Exception):
    """儲存相關錯誤基類"""
    pass

class ContentNotFoundError(StorageError):
    """內容檔案不存在"""
    pass

class ContentLoadError(StorageError):
    """內容載入失敗"""
    pass

class ArticleNotFoundError(StorageError):
    """文章記錄不存在"""
    pass

class StorageIntegrityError(StorageError):
    """儲存完整性錯誤"""
    pass
```

## 使用範例

### 儲存文章
```python
# 1. 初始化儲存管理器
storage = ContentStorage("data/index.db")

# 2. 準備文章資料 (來自 RSS 抓取)
article_data = {
    'source_id': 1,
    'title': "New DeFi Protocol Launch",
    'url': "https://example.com/article",
    'content': "<html><body>完整文章內容...</body></html>",
    'lead': "DeFi protocol announces launch...",
    'published': datetime.now(),
    'content_hash': "abc123...",
    'content_size': 1024
}

# 3. 儲存文章
article_id, content_path = storage.save_article(article_data)
print(f"文章已儲存: ID {article_id}, 路徑 {content_path}")
```

### 載入內容
```python
# 1. 初始化載入器
loader = ContentLoader()

# 2. 直接載入內容
content = loader.load_article_content("2024/09/article_abc12345.html")

# 3. 根據 ID 載入
content = loader.load_article_by_id("data/index.db", article_id=123)
```

### 儲存管理
```python
# 1. 初始化管理器
manager = StorageManager("data/index.db")

# 2. 查看統計
stats = manager.get_storage_stats()
print(f"總文章數: {stats['total_articles']}")
print(f"內容總大小: {stats['content_size_bytes'] / 1024 / 1024:.1f} MB")

# 3. 完整性檢查
issues = manager.validate_integrity()
if issues['missing_files']:
    print(f"發現 {len(issues['missing_files'])} 個遺失檔案")

# 4. 清理孤立檔案
deleted = manager.cleanup_orphaned_files()
print(f"刪除 {deleted} 個孤立檔案")
```

## 配置選項

```python
# storage_config.py
STORAGE_CONFIG = {
    # 目錄結構
    'CONTENT_ROOT': "data/content",
    'TEMP_ROOT': "temp",
    
    # 檔案管理
    'MAX_FILE_SIZE_MB': 10,
    'ALLOWED_EXTENSIONS': ['.txt', '.html', '.json', '.md'],
    
    # 完整性檢查
    'INTEGRITY_CHECK_INTERVAL_DAYS': 7,
    'HASH_VERIFICATION_SAMPLE_RATE': 0.1,  # 10% 抽樣
    
    # 清理策略
    'AUTO_CLEANUP_ORPHANED_FILES': True,
    'KEEP_TEMP_FILES_DAYS': 3
}
```

---
**相關模組：** 
- [01-RSS_SOURCES.md](01-RSS_SOURCES.md) (提供文章資料)
- [03-STAGE1_FILTER.md](03-STAGE1_FILTER.md) (使用索引資料)
- [04-STAGE2_ANALYSIS.md](04-STAGE2_ANALYSIS.md) (載入完整內容)