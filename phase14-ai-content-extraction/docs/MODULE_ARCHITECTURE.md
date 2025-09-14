# Phase 14 程式碼模組架構設計

## 1. 模組概覽

### 1.1 核心模組 (src/)
```
src/
├── models.py              # 簡化資料模型：URLRecord, ContentResult
├── gemini_client.py       # Gemini API 客戶端和提示詞
├── url_loader.py          # 從 Phase 8 SQLite 讀取 URL
├── content_processor.py   # 主要處理邏輯
├── error_logger.py        # 錯誤日誌（月度檔案）
└── utils.py              # 檔案命名和字元處理
```

### 1.2 主程式
```
main.py                   # 命令列入口
```

### 1.3 配置檔案
```
.env                      # API Key 和基本設定
```

## 2. 詳細模組設計

### 2.1 資料模型 (models.py)
**職責**: 定義極簡資料結構

```python
class URLRecord:
    """Phase 8 資料庫記錄（直接對應 SQLite 欄位）"""
    id: int
    url: str
    title: str
    published: Optional[datetime]    # 篩選用：發布時間
    result: str                      # 篩選用：relevant/irrelevant
    confidence: str                  # 篩選用：high/medium/low

class ContentResult:
    """處理結果（極簡）"""
    url_id: int              # 對應 Phase 8 記錄 ID
    success: bool            # 處理是否成功
    content: str             # YAML frontmatter + Markdown 內容
    error_message: str       # 失敗時的錯誤訊息（可選）
```

**就這麼簡單。**

### 2.2 Gemini 客戶端 (gemini_client.py)
**職責**: Gemini API 調用和提示詞管理

```python
CONTENT_EXTRACTION_PROMPT = """
請訪問以下網址並抓取主要內容，然後進行清洗和格式化：

URL: {url}

請以以下格式回應：
---
summary: "一句話摘要"
keywords: ["關鍵詞1", "關鍵詞2", "關鍵詞3"]
related_topics: ["相關主題1", "相關主題2"]
---

# 文章標題

清洗後的文章內容...
"""

class GeminiClient:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash")

    async def extract_content(self, url: str) -> ContentResult:
        """抓取並清洗網頁內容，直接返回結果"""

    def _handle_api_error(self, error: Exception) -> str:
        """將 API 錯誤轉換為錯誤訊息字串"""
```

### 2.3 URL 載入器 (url_loader.py)
**職責**: 從 Phase 8 SQLite 資料庫讀取 URL 記錄（重用 Phase 11 的 sqlite_reader.py）

```python
class URLLoader:
    def __init__(self, phase8_db_path: str)

    def load_urls(self, limit: int = None,
                  result_filter: str = "relevant",
                  confidence_filter: str = "high") -> List[URLRecord]:
        """從 Phase 8 資料庫載入 URL，支援基本篩選"""
        # 使用 Phase 11 的 sqlite_reader.py 實作
```

### 2.4 內容處理器 (content_processor.py)
**職責**: 主要處理邏輯和檔案輸出

```python
class ContentProcessor:
    def __init__(self, gemini_client: GeminiClient, output_dir: str)

    async def process_url(self, url_record: URLRecord) -> ContentResult:
        """處理單一 URL：API 調用 + 檔案輸出"""

    def _save_markdown(self, url_id: int, title: str, content: str) -> str:
        """保存 Markdown 檔案，返回檔案路徑"""

    def _sanitize_filename(self, title: str) -> str:
        """處理檔案系統不允許的字元"""
```

### 2.5 錯誤日誌器 (error_logger.py)
**職責**: 月度錯誤日誌管理

```python
class ErrorLogger:
    def __init__(self, logs_dir: str = "data/output/logs")

    def log_error(self, url_id: int, error_type: str, url: str, message: str):
        """寫入月度錯誤日誌"""
        # 格式: 2025-01-15T14:30:22Z | URL_ID:1247 | API_TIMEOUT | https://... | message

    def _get_monthly_log_path(self) -> str:
        """取得當月日誌檔案路徑 (YYYY-MM-errors.log)"""
```

### 2.6 工具函數 (utils.py)
**職責**: 檔案命名和字元處理

```python
def sanitize_filename(title: str) -> str:
    """處理檔案系統不允許的字元，替換為底線"""

def create_filename(url_id: int, title: str) -> str:
    """生成檔案名: {url_id}_{title}.md"""
```

## 3. 主程式架構 (main.py)

```python
async def main():
    """極簡主程式"""

    # 解析參數
    args = parse_arguments()

    # 初始化組件
    url_loader = URLLoader(db_path=os.getenv('PHASE8_DB_PATH'))
    gemini_client = GeminiClient(api_key=os.getenv('GEMINI_API_KEY'))
    content_processor = ContentProcessor(gemini_client, output_dir="data/output")
    error_logger = ErrorLogger()

    # 載入 URL 清單
    urls = url_loader.load_urls(
        limit=args.limit,
        result_filter="relevant",
        confidence_filter="high"
    )

    # 逐一處理
    success_count = 0
    for url_record in urls:
        try:
            print(f"Processing {url_record.id}: {url_record.title[:50]}...", end=" ")
            result = await content_processor.process_url(url_record)

            if result.success:
                print("✓")
                success_count += 1
            else:
                print("✗", f"({result.error_message})")
                error_logger.log_error(url_record.id, "PROCESSING_FAILED", url_record.url, result.error_message)

        except Exception as e:
            print("✗", f"({str(e)})")
            error_logger.log_error(url_record.id, "UNEXPECTED_ERROR", url_record.url, str(e))

    print(f"\nCompleted: {success_count} success, {len(urls) - success_count} failed")

if __name__ == "__main__":
    asyncio.run(main())
```

## 4. 模組依賴關係

```
main.py
├── url_loader.py (使用 Phase 11 的 sqlite_reader.py)
├── content_processor.py
│   └── gemini_client.py
├── error_logger.py
├── models.py (被所有模組使用)
└── utils.py (檔案命名函數)
```

**就這麼簡單。**

## 5. 設計原則

這個極簡架構設計確保了：
- **單一職責**: 每個模組只做一件事
- **低複雜度**: 避免過度工程化
- **直接依賴**: 不使用複雜的抽象層
- **快速實作**: 符合迭代實驗的快速驗證需求

**核心理念**: 用 AI 原生能力取代複雜技術棧，專注於結果而非過程。