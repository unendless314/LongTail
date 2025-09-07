# Phase 9 實現參考文檔

## 📋 數據結構定義

### 核心數據類型

```python
# URL 資料結構（匹配 Phase 8 資料庫 articles_index 表）
@dataclass
class URLRecord:
    id: int                    # articles_index.id - 用於序列化爬蟲和檔案命名
    title: str                 # articles_index.title - 傳遞至存儲層用於檔案命名
    url: str                   # articles_index.url - 用於爬蟲目標
    published: datetime        # articles_index.published - 用於查詢篩選
    result: str               # articles_index.stage1_result - 用於查詢篩選 (relevant/irrelevant/uncertain/error)
    confidence: str           # articles_index.stage1_confidence - 用於查詢篩選 (high/medium/low/unknown)
```

```python
# 爬取結果
@dataclass
class CrawlResult:
    url: str                        # 爬取的 URL
    markdown: str                   # 轉換後的 Markdown 內容
    status: str                     # 爬取狀態: success/failed
    error: Optional[str] = None     # 簡單錯誤類型: network_error/timeout_error/parse_error等
    timestamp: datetime = field(default_factory=datetime.now)  # 爬取時間戳（日誌記錄必需）
```

```python
# LLM 處理結果
@dataclass
class LLMResult:
    processed_content: str
    status: str             # 'success' | 'failed'
    error: Optional[str] = None
```

### 檔案存儲結構

```
data/
├── output/
│   ├── raw/                    # 原始 Markdown 檔案
│   └── processed/              # 處理後的結構化資料
├── logs/                       # 事件日誌
└── analytics/                  # 分析報告
```

### 檔案命名規範

- **原始檔案**: `{id}_{project}_{safe_title}.md`
- **處理檔案**: `{id}_{project}_{safe_title}_processed.md`
- **日誌檔案**: `{category}_YYYY-MM-DD.{format}`
- **報告檔案**: `report_YYYY-MM-DD.json`

**命名範例**:
```
# 原始檔案範例
123_ethereum_layer2-analysis.md
456_uniswap_defi-protocol-review.md

# 對應的加工檔案  
123_ethereum_layer2-analysis_processed.md
456_uniswap_defi-protocol-review_processed.md

# 日誌檔案範例
crawl_2024-01-15.log
llm_2024-01-15.log
system_2024-01-15.log
```

## 🔌 API 接口完整規範

### input.sqlite_reader

#### SQLiteReader

```python
class SQLiteReader:
    def __init__(self, db_path: str):
        """初始化數據庫連接，從環境變數讀取預設篩選條件"""
        
    def query(self, 
             result: Optional[List[str]] = None,         # stage1_result 篩選，None 則使用 .env 預設值
             confidence: Optional[List[str]] = None,     # stage1_confidence 篩選，None 則使用 .env 預設值
             published_from: Optional[datetime] = None,  # 發布時間範圍 - 起始，None 則使用 .env 預設值
             published_to: Optional[datetime] = None,    # 發布時間範圍 - 結束，None 則使用 .env 預設值
             ) -> List[URLRecord]:
        """查詢符合條件的 URL 記錄
        
        Args:
            result: 篩選結果清單，None 時使用 DEFAULT_RESULT_FILTER 環境變數
            confidence: 信心度清單，None 時使用 DEFAULT_CONFIDENCE_FILTER 環境變數
            published_from: 發布時間起始點，None 時使用 DEFAULT_PUBLISHED_FROM 環境變數
            published_to: 發布時間結束點，None 時使用 DEFAULT_PUBLISHED_TO 環境變數
            
        Returns:
            符合條件的 URLRecord 清單，按發布時間降序排序      
        
```

**資料庫映射表**：
| API 參數 | Phase 8 資料庫欄位 | 取值範圍 | 說明 |
|---------|------------------|----------|------|
| `result` | `articles_index.stage1_result` | relevant/irrelevant/uncertain/error | 篩選結果 |
| `confidence` | `articles_index.stage1_confidence` | high/medium/low/unknown | AI 信心度 |
| `published_from/to` | `articles_index.published` | datetime | 發布時間範圍 |
| 返回 `id` | `articles_index.id` | int | 文章主鍵 |
| 返回 `title` | `articles_index.title` | str | 文章標題 |
| 返回 `url` | `articles_index.url` | str | 文章 URL |
| 返回 `published` | `articles_index.published` | datetime | 發布時間 |

### input.csv_reader

```python
class CSVReader:
    def __init__(self, csv_path: str):
        """初始化 CSV 讀取器"""
        
    def read_urls_one_by_one(self) -> Iterator[URLRecord]:
        """逐一讀取 CSV 中的 URL 記錄"""
```

### crawl.web_crawler

#### WebCrawler

```python
class WebCrawler:
    def __init__(self, 
                 timeout: Optional[int] = None, 
                 user_agent: Optional[str] = None,
                 javascript_enabled: Optional[bool] = None):
        """初始化爬取器配置
        
        Args:
            timeout: 超時時間，None 時使用 CRAWL_TIMEOUT 環境變數（預設 30 秒）
            user_agent: User Agent，None 時使用 CRAWL_USER_AGENT 環境變數
            javascript_enabled: 是否啟用 JavaScript 渲染，None 時使用 CRAWL_JAVASCRIPT 環境變數（預設 True）
        """
        
    def crawl(self, url: str) -> CrawlResult:
        """爬取單個 URL，返回 Markdown 格式內容"""
        
```

#### RetryHandler

```python
class RetryHandler:
    def retry_crawl(self, crawl_func, url: str, 
                   max_attempts: Optional[int] = None,
                   retry_interval: Optional[int] = None):
        """重試網頁爬取操作，網絡不穩定時重試
        
        Args:
            max_attempts: 最大重試次數，None 時使用 CRAWL_RETRIES 環境變數（預設 3）
            retry_interval: 重試間隔秒數，None 時使用 CRAWL_WAIT_TIME 環境變數（預設 2 秒）
        """
    
    def should_retry(self, error) -> bool:
        """判斷錯誤類型是否應該重試（503、超時可重試，404、403不重試）"""
```

### llm.api_client

#### LLMClient

```python
class LLMClient:
    def __init__(self, 
                 provider: Optional[str] = None, 
                 model: Optional[str] = None,
                 temperature: Optional[float] = None,
                 max_completion_tokens: Optional[int] = None,
                 api_key: Optional[str] = None):
        """初始化 LLM 客戶端
        
        Args:
            provider: LLM 提供商，None 時使用 LLM_PROVIDER 環境變數（預設 openai）
            model: 模型名稱，None 時使用 LLM_MODEL 環境變數（預設 gpt-5-mini）
            temperature: 溫度參數，None 時使用 LLM_TEMPERATURE 環境變數（預設 1）
            max_completion_tokens: 最大輸出 token 數，None 時使用 LLM_MAX_TOKENS 環境變數（預設 8000）
            api_key: API Key，None 時根據 provider 使用對應環境變數 (OPENAI_API_KEY/ANTHROPIC_API_KEY)
        """
        
    def call_API(self, content: str, prompt: str) -> LLMResult:
        """調用 LLM API，返回結構化數據
        
        Args:
            content: 要處理的 Markdown 內容
            prompt: 系統 prompt 指令
            
        Returns:
            LLMResult: 包含處理結果、狀態和錯誤信息
            
        Raises:
            LLMAPIError: API 調用失敗時拋出
        """
        
    def get_token_usage(self, prompt: str, completion: str = "") -> dict:
        """計算 prompt 與 completion 的 token 使用量

        Args:
            prompt (str): 輸入文本
            completion (str, optional): 模型輸出文本，預設為空字串

        Returns:
            dict: {
                "prompt_tokens": int,
                "completion_tokens": int,
            }
        """
```

### llm.prompt_loader

#### PromptLoader

```python
class PromptLoader:
    def __init__(self, prompts_dir: Optional[str] = None):
        """初始化 Prompt 載入器
        
        Args:
            prompts_dir: prompt 模板目錄，None 時使用 PROMPTS_DIR 環境變數（預設 prompts）
        """
        
    def load_template(self, template_name: Optional[str] = None) -> str:
        """從檔案載入 prompt 模板
        
        Args:
            template_name: prompt 模板檔案名稱（不含 .txt 副檔名），
                          None 時使用 DEFAULT_PROMPT 環境變數（預設 v1_basic）
        """
    
    def build_prompt(self, template: str, variables: dict) -> str:
        """將變數填入模板，組裝完整 prompt"""
```

### llm.response_parsers

#### ResponseParser

```python
class ResponseParser:
    def parse(self, response: str) -> ParsedResult:
        """解析統一接口"""
    
class ProjectInfoParser(ResponseParser):
    """項目資訊解析器"""
    
class ContentSummaryParser(ResponseParser):
    """內容摘要解析器"""
    
class StructuredDataParser(ResponseParser):
    """結構化數據解析器"""
```

### storage.raw_storage

#### RawStorage

```python
class RawStorage:
    def __init__(self, output_dir: str):
        """初始化原始存儲"""
        
    def save_markdown_file(self, 
                          article_id: int, 
                          content: str,
                          title: str,
                          project: str) -> str:
        """保存原始 Markdown 檔案
        
        Args:
            article_id: 文章 ID
            content: Markdown 內容
            title: 文章標題（用於檔名）
            project: 項目名稱（來自 LLM，用於檔名）
            
        Returns:
            檔案路徑（成功時），失敗時拋出 FileSystemError
        """
```

### storage.processed_storage

#### ProcessedStorage

```python
class ProcessedStorage:
    def __init__(self, output_dir: str):
        """初始化處理結果存儲"""
        
    def save_processed_file(self, 
                           article_id: int,
                           content: str,
                           title: str,
                           project: str) -> str:
        """保存處理後的結構化資料
        
        Returns:
            檔案路徑（成功時），失敗時拋出 FileSystemError
        """
```

### storage.event_storage

#### EventStorage

```python
class EventStorage:
    def __init__(self, logs_dir: str = "data/logs"):
        """初始化事件存儲"""
        
    def log_event(self, 
                 event_type: str, 
                 article_id: int,
                 context: Dict[str, Any],
                 category: str = "system") -> None:
        """記錄事件
        
        Args:
            event_type: 事件類型 (crawl_started, llm_success 等)
            article_id: 關聯的文章 ID
            context: 事件上下文資料
            category: 事件分類 (crawl, llm, system)
        """
```

### storage.progress_storage

#### ProgressStorage

```python
class ProgressStorage:
    def __init__(self, storage_path: str = "data/progress.db"):
        """初始化進度存儲"""
        
    def save_status(self, 
                   article_id: int,
                   status: str,
                   started_at: Optional[datetime] = None,
                   completed_at: Optional[datetime] = None,
                   error_message: Optional[str] = None,
                   input_tokens: Optional[int] = None,
                   output_tokens: Optional[int] = None) -> None:
        """保存處理狀態和 token 使用統計
        
        Args:
            status: pending/processing/success/failed
            input_tokens: LLM 輸入 token 數量
            output_tokens: LLM 輸出 token 數量
        """
        
    def get_stats(self) -> Dict[str, Any]:
        """獲取統計信息
        
        Returns:
            包含 total_articles, processed_count, success_count, 
            failed_count, unit_processing_time, token_usage 等統計數據的字典
        """
```

### storage.analytics_storage

#### AnalyticsStorage

```python
class AnalyticsStorage:
    def __init__(self, analytics_dir: str = "data/analytics"):
        """初始化分析存儲"""
        
    def save_daily_report(self, 
                         date: str,
                         stats: Dict[str, Any],
                         error_summary: Dict[str, int],
                         performance_metrics: Dict[str, float]) -> str:
        """保存日報告
        
        Args:
            date: 報告日期 YYYY-MM-DD
            stats: 統計數據
            error_summary: 錯誤類型統計
            performance_metrics: 性能指標
            
        Returns:
            報告檔案路徑
        """
```

### coordinator.process_scheduler

#### ProcessScheduler

```python
class ProcessScheduler:
    def __init__(self, 
                 sqlite_reader: SQLiteReader,
                 web_crawler: WebCrawler,
                 llm_client: LLMClient,
                 raw_storage: RawStorage,
                 processed_storage: ProcessedStorage):
        """初始化處理協調器"""
    
    def get_next_article(self) -> Optional[Dict]:
        """獲取下一個待處理的文章"""
    
    def mark_completed(self, article_id: int, success: bool) -> None:
        """標記文章處理完成"""
        
    def mark_failed(self, article_id: int, error: str):
        """標記文章處理失敗"""
```

### analytics.progress_tracker

#### ProgressReporter

```python
class ProgressReporter:
    def __init__(self):
        """初始化進度報告器"""
    
    def print_progress(self, current: int, total: int) -> None:
        """打印當前進度"""
    
    def print_final_report(self) -> None:
        """打印最終報告"""
```

## ⚙️ 配置和環境變數

**完整配置請參考**: [`.env.example`](../.env.example)

系統所有配置均通過環境變數管理，包含：路徑配置、爬蟲設定、LLM API、Prompt 模板、數據篩選、日誌級別、性能限制、開發調試等。

使用方法：
```bash
# 複製範例配置文件
cp .env.example .env

# 編輯並填入實際配置值
# 至少需要設定: OPENAI_API_KEY 或 ANTHROPIC_API_KEY
```

## 🔒 錯誤處理規範

### 錯誤分類

```python
class ErrorTypes:
    NETWORK_ERROR = "network_error"    # 爬蟲網路錯誤
    API_ERROR = "api_error"           # LLM API 錯誤
    STORAGE_ERROR = "storage_error"    # 檔案存儲錯誤
```

### 異常處理

使用 Python 內建 `Exception` 進行錯誤處理，搭配錯誤分類字符串記錄：

```python
try:
    result = crawler.crawl(url)
except Exception as e:
    logging.error(f"{ErrorTypes.NETWORK_ERROR}: {e}")
    # 繼續處理下一個 URL，符合 MVP「失敗允許」原則
```

### 重試策略

- **爬蟲重試**：最多 3 次，適用於網路錯誤
- **LLM API**：不重試，避免額外費用
- **檔案操作**：不重試，立即失敗

### 日誌分類

```python
LOG_CATEGORIES = ["crawl", "llm", "system"]
```

### 事件類型

```python
EVENT_TYPES = {
    # 系統處理流程事件
    'process_started': 'article_id, url, title',
    'process_completed': 'article_id, unit_processing_time, success',
    'process_failed': 'article_id, error_type, error_message',
    
    # 爬蟲相關事件
    'crawl_success': 'article_id',
    'crawl_failed': 'article_id, error_type, error_message',
    'crawl_retry': 'article_id, attempt_number, error_message',
    
    # LLM 處理事件
    'llm_success': 'article_id, tokens_used, processing_time',
    'llm_failed': 'article_id, error_type, error_message',
    
    # 存儲事件
    'raw_storage_success': 'article_id',
    'processed_storage_success': 'article_id',
    'storage_failed': 'article_id, error_type, error_message',
    
    # 系統狀態事件
    'batch_started': 'total_articles, filter_conditions',
    'batch_completed': 'total_processed, success_count, failed_count',
}
```

---

## 🧪 測試實現

**測試框架**: 使用 pytest，測試代码位於 `tests/` 目錄

**注意**: 測試實現細節未在此文檔中規範，允許開發者根據實際需求靈活調整測試策略和實現方式。測試結構參考 [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) 中的測試策略章節。

---

## 📚 相關文檔

- **[CLAUDE.md](../CLAUDE.md)** - 開發指引和模組索引
- **[PRD.md](PRD.md)** - 產品需求和功能規劃
- **[SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)** - 系統架構設計