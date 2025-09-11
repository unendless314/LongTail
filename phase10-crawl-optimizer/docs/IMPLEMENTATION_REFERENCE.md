# Phase 10 實現參考文檔

## 📋 核心資料結構

### URL 記錄格式

```python
@dataclass
class URLRecord:
    """從 Phase 8 資料庫讀取的 URL 記錄"""
    id: int                    # articles_index.id
    title: str                 # articles_index.title  
    url: str                   # articles_index.url
```

### 爬取結果格式

```python
@dataclass
class CrawlResult:
    """爬取結果 - 極簡版本"""
    url_record: URLRecord      # 原始 URL 記錄
    content_type: str          # 'raw' | 'filtered'
    markdown_content: str      # 爬取的 Markdown 內容
    success: bool              # 爬取是否成功
    file_path: str             # 保存的檔案路徑
    error_message: Optional[str] = None  # 錯誤訊息（如有）
```

## 🔌 實現規範

### 主程式結構 (crawl_test.py)

```python
#!/usr/bin/env python3
"""
Phase 10 極簡爬蟲過濾測試器
"""

import os
import asyncio
import argparse
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional

# 載入過濾配置
from filter_config import FILTER_PARAMS
# 複用 Phase 9 的資料庫讀取器
from sqlite_reader import SQLiteReader

class CrawlTester:
    """雙重爬取測試器"""
    
    def __init__(self):
        self.setup_output_dirs()
        
    def setup_output_dirs(self):
        """建立輸出目錄"""
        Path("results/raw").mkdir(parents=True, exist_ok=True)
        Path("results/filtered").mkdir(parents=True, exist_ok=True)
        
    async def crawl_url(self, url_record: URLRecord):
        """對單一 URL 執行雙重爬取"""
        # 動態載入 crawl4ai
        import crawl4ai
        
        async with crawl4ai.AsyncWebCrawler() as crawler:
            # Raw 爬取
            await self._crawl_and_save(crawler, url_record, "raw", {})
            
            # Filtered 爬取
            await self._crawl_and_save(crawler, url_record, "filtered", FILTER_PARAMS)
    
    async def _crawl_and_save(self, crawler, url_record: URLRecord, 
                             content_type: str, params: dict):
        """執行爬取並保存結果"""
        try:
            result = await crawler.arun(url=url_record.url, **params)
            
            if result.success:
                content = result.markdown
                file_path = self._get_file_path(url_record, content_type)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                    
                print(f"✅ {content_type}: {url_record.id} - {url_record.title[:50]}...")
            else:
                print(f"❌ {content_type}: {url_record.id} - 爬取失敗")
                
        except Exception as e:
            print(f"💥 {content_type}: {url_record.id} - 異常: {e}")
    
    def _get_file_path(self, url_record: URLRecord, content_type: str) -> str:
        """產生檔案路徑"""
        safe_title = self._safe_filename(url_record.title)
        filename = f"{url_record.id}_{safe_title}.md"
        return f"results/{content_type}/{filename}"
    
    def _safe_filename(self, title: str) -> str:
        """產生安全的檔案名稱"""
        import re
        safe = re.sub(r'[^\w\s-]', '', title)
        safe = re.sub(r'[-\s]+', '-', safe)
        return safe[:50].strip('-')

async def main():
    """主程式進入點"""
    parser = argparse.ArgumentParser(description='Phase 10 爬蟲過濾測試')
    parser.add_argument('--sample', type=int, default=10, 
                       help='抽樣 URL 數量 (預設: 10)')
    args = parser.parse_args()
    
    # 載入環境變數
    from dotenv import load_dotenv
    load_dotenv()
    
    db_path = os.getenv('PHASE8_DB_PATH')
    if not db_path or not os.path.exists(db_path):
        print("❌ 錯誤: 請設定正確的 PHASE8_DB_PATH")
        return
    
    # 讀取 URL（使用 Phase 9 的 SQLiteReader）
    reader = SQLiteReader(db_path)
    urls = reader.query(result="relevant", limit=args.sample)
    
    if not urls:
        print("❌ 未找到相關 URL")
        return
    
    print(f"🎯 開始測試 {len(urls)} 個 URL...")
    print(f"📁 結果將保存到 results/raw/ 和 results/filtered/")
    
    # 執行雙重爬取
    tester = CrawlTester()
    for url_record in urls:
        await tester.crawl_url(url_record)
    
    print("✨ 測試完成！請手動檢查 results/ 資料夾中的結果")

if __name__ == "__main__":
    asyncio.run(main())
```

### 配置檔案結構 (filter_config.py)

```python
"""
Phase 10 過濾參數配置
修改此檔案來測試不同的過濾效果
"""

# 你想測試的 crawl4ai 過濾參數
FILTER_PARAMS = {
    # 基礎標籤過濾
    'excluded_tags': ['header', 'footer', 'nav', 'aside', 'form'],
    
    # 鏈接過濾
    'exclude_social_media_links': True,
    'exclude_external_links': True,
    
    # 內容過濾
    'word_count_threshold': 15,
    
    # 可選：內容區域聚焦
    # 'css_selector': 'article, main, .content, .post-content',
    
    # 可選：移除外部圖片
    # 'exclude_external_images': True,
    
    # 任何其他 crawl4ai 支援的參數...
}

# 參數說明：
# excluded_tags: 排除的 HTML 標籤
# exclude_social_media_links: 排除社交媒體鏈接
# exclude_external_links: 排除外部鏈接
# word_count_threshold: 忽略少於 N 個單詞的文本塊
# css_selector: 只擷取符合此選擇器的內容
```

### 環境配置 (.env.example)

```bash
# Phase 8 資料庫路徑
PHASE8_DB_PATH=/Users/your-username/Documents/LongTail/phase8-smart-screening/data/index.db
```

### SQLiteReader 複用 (sqlite_reader.py)

**直接從 Phase 9 複製**:
```bash
# 複製 Phase 9 的資料庫讀取器
cp ../phase9-url-crawler/src/input/sqlite_reader.py ./sqlite_reader.py
```

**使用方法**:
```python
from sqlite_reader import SQLiteReader

reader = SQLiteReader(db_path)
urls = reader.query(result="relevant", limit=10)
```

### 依賴管理 (requirements.txt)

```
crawl4ai>=0.7.0
python-dotenv>=1.0.0
```

## 📁 檔案輸出規範

### 檔案命名規範

**格式**: `{article_id}_{safe_title}.md`

**範例**:
```
results/raw/123_bitcoin-layer2-analysis.md
results/filtered/123_bitcoin-layer2-analysis.md
```

### 內容格式

**檔案內容結構**:
```markdown
<!-- Phase 10 爬取結果 -->
<!-- URL: https://example.com/article -->
<!-- Type: raw | filtered -->
<!-- Timestamp: 2024-XX-XX -->

{爬取的 Markdown 內容}
```

### 目錄結構

**輸出目錄**:
```
results/
├── raw/                    # 原始爬取結果
│   ├── 123_article-1.md
│   ├── 456_article-2.md
│   └── ...
└── filtered/               # 過濾後結果
    ├── 123_article-1.md
    ├── 456_article-2.md
    └── ...
```

## 🔧 核心函數規範

### Phase 8 資料庫查詢（SQLiteReader）

```python
def query(self, result: str = "relevant", limit: int = None) -> List[URLRecord]:
    """
    從 Phase 8 資料庫查詢 URL（複用 Phase 9 實現）
    
    Args:
        result: 篩選結果類型（"relevant", "irrelevant", "uncertain"）
        limit: 限制返回數量
        
    Returns:
        URL 記錄清單
        
    Raises:
        DatabaseError: 資料庫連接或查詢錯誤
    """
```

### 雙重爬取執行

```python
async def crawl_url(self, url_record: URLRecord):
    """
    對單一 URL 執行雙重爬取（raw + filtered）
    
    Args:
        url_record: URL 記錄
        
    Side Effects:
        - 在 results/raw/ 建立原始結果檔案
        - 在 results/filtered/ 建立過濾結果檔案
        - 輸出處理狀態到控制台
    """
```

### 檔案安全命名

```python
def _safe_filename(self, title: str) -> str:
    """
    將文章標題轉換為安全的檔案名稱
    
    Args:
        title: 原始文章標題
        
    Returns:
        安全的檔案名稱（去除特殊字元，長度限制）
        
    Rules:
        - 移除非字母數字字元
        - 空白轉連字號
        - 長度限制 50 字元
        - 去除前後連字號
    """
```

## 🚀 使用流程

### 基本使用

```bash
# 1. 安裝依賴
pip install -r requirements.txt

# 2. 設定環境
cp .env.example .env
# 編輯 .env 設定 PHASE8_DB_PATH

# 3. 執行測試
python crawl_test.py --sample 10
```

### 參數調整流程

```bash
# 1. 檢查當前結果
ls results/raw/
ls results/filtered/

# 2. 修改過濾參數
vim filter_config.py

# 3. 重新測試（會覆蓋 filtered/ 結果）
python crawl_test.py --sample 10

# 4. 對比效果
diff results/raw/123_example.md results/filtered/123_example.md
```

### 結果檢查方法

**手動對比**:
```bash
# 查看檔案大小差異
ls -la results/raw/ results/filtered/

# 對比具體內容
diff results/raw/123_example.md results/filtered/123_example.md

# 或使用視覺化對比工具
code --diff results/raw/123_example.md results/filtered/123_example.md
```

## ⚠️ 注意事項

### 錯誤處理

**常見錯誤**:
1. **資料庫路徑錯誤**: 檢查 `.env` 中的 `PHASE8_DB_PATH`
2. **爬取超時**: 某些網站響應慢，屬正常現象
3. **檔案權限**: 確保 `results/` 目錄可寫

**錯誤恢復**:
- 單一 URL 失敗不影響其他 URL 處理
- 可重新運行覆蓋失敗的結果
- 調整 `--sample` 參數減少測試範圍

### 性能考量

**建議限制**:
- 樣本數量: 5-50 個 URL
- 單次運行時間: 5-30 分鐘
- 檔案總大小: < 10MB

**優化建議**:
- 先用小樣本（5 個）快速測試
- 滿意後再用大樣本（20-50 個）驗證
- 避免同時運行多個實例

## 📚 整合參考

### Phase 9 集成方式

**步驟**:
1. 在 Phase 10 確定最佳 `FILTER_PARAMS`
2. 複製參數到 Phase 9 的 `config.py`
3. 在 Phase 9 `WebCrawler` 中添加條件加載

**集成代碼範例**:
```python
# Phase 9 config.py
OPTIMAL_FILTER_PARAMS = {
    # 從 Phase 10 實驗確定的最佳參數
    'excluded_tags': ['header', 'footer', 'nav', 'aside'],
    'exclude_social_media_links': True,
    'word_count_threshold': 15
}

# Phase 9 WebCrawler
def _build_arun_params(self, url: str, supported_params: set) -> Dict[str, Any]:
    params = {'url': url}
    
    # 其他現有參數邏輯...
    
    # 新增：條件式過濾參數
    if self._config.CONTENT_FILTER_ENABLED:
        params.update(OPTIMAL_FILTER_PARAMS)
        
    return params
```