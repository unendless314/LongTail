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

**檔名清理規則**（使用 `src/errors.FileNameUtils`）：
1. Unicode NFKD 正規化 + 轉小寫
2. 空白轉連字號 (`-`)
3. 移除非列印字元和危險字元（保留 `\w\-_\.`）
4. 合併多個連續連字號
5. 長度限制 200 字元
6. 移除前後連字號
7. 空字串時使用 `untitled`

**檔案格式**：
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

# 特殊字元處理範例
789_bitcoin_price-analysis-q1-2024.md  # 原標題: "Price Analysis Q1 2024!"
```

**檔名碰撞處理策略**：
- `overwrite`: 覆寫現有檔案（預設）
- `skip`: 跳過已存在檔案
- `increment`: 添加序號 `_1`, `_2`, ...`

## 🔌 API 接口完整規範

### input.sqlite_reader

#### SQLiteReader

**Schema 假設**：
- **數據庫表**: `articles_index`
- **必需欄位**:
  - `id` (INTEGER) - 文章主鍵
  - `title` (TEXT) - 文章標題
  - `url` (TEXT) - 文章 URL
  - `published` (TIMESTAMP) - 發布時間，可為 NULL
  - `stage1_result` (TEXT) - 篩選結果：relevant/irrelevant/uncertain/error
  - `stage1_confidence` (TEXT) - AI 信心度：high/medium/low/unknown
- **欄位映射**: `result` ← `stage1_result`, `confidence` ← `stage1_confidence`

```python
class SQLiteReader:
    def __init__(self, db_path: Optional[str] = None, config: Optional[Config] = None):
        """
        初始化 SQLite 讀取器，支持依賴注入
        
        Args:
            db_path: 數據庫路徑，None 時使用 config.DB_PATH
            config: 配置實例，None 時創建新 Config 實例
        """
        
    def query(self, 
             result: Optional[List[str]] = None,         # stage1_result 篩選
             confidence: Optional[List[str]] = None,     # stage1_confidence 篩選
             published_from: Optional[datetime] = None,  # 發布時間範圍 - 起始
             published_to: Optional[datetime] = None,    # 發布時間範圍 - 結束
             ) -> List[URLRecord]:
        """
        查詢符合條件的 URL 記錄
        
        **重要安全策略**：
        - 至少需要一個篩選條件（result/confidence/published_from/published_to 其一）避免無條件大查詢
        - 僅當所有參數都為 None 時才使用 config 預設值
        - 無任何條件時拋出 ValueError
        - 空結果時回傳空 list（不拋錯）
        - 結果按 `published IS NULL ASC, published DESC` 排序
        
        Args:
            result: 篩選結果清單，None 時不篩選 result
            confidence: 信心度清單，None 時不篩選 confidence
            published_from: 發布時間起始點，None 時不篩選起始時間
            published_to: 發布時間結束點，None 時不篩選結束時間
            
        Returns:
            符合條件的 URLRecord 清單，按發布時間降序排序（NULL 值在最後）
            
        Raises:
            ValueError: 當參數無效或數據庫操作失敗時
        """
```

**依賴注入使用範例**：
```python
# 生產環境 - 使用默認配置
config = Config()
with SQLiteReader(db_path=None, config=config) as reader:
    records = reader.query(result=['relevant'])

# 測試環境 - 注入測試配置
test_config = Config(env_dict={'DEFAULT_RESULT_FILTER': 'relevant'})
with SQLiteReader(db_path='/tmp/test.db', config=test_config) as reader:
    records = reader.query()  # 使用 config 預設值

# 明確參數 - 不使用預設值  
with SQLiteReader(db_path='data/index.db') as reader:
    records = reader.query(
        result=['relevant', 'uncertain'],
        confidence=['high'],
        published_from=datetime(2024, 1, 1)
    )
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

### input.csv_reader *(MVP 不測試)*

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
            retry_interval: 重試間隔秒數，None 時使用 RETRY_INTERVAL 環境變數（預設 2 秒）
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
        """
        計算 prompt 與 completion 的 token 使用量
        
        **簡化計算規則**（用於測試一致性）：
        - 簡單分詞：以空白和標點符號分割
        - 中文字元：每字算 1.5 tokens
        - 英文單詞：每詞算 1 token
        - 標點符號：每個算 0.25 token
        - 最小值：1 token
        
        注意：此為估算規則，實際 API token 消耗可能有差異

        Args:
            prompt (str): 輸入文本
            completion (str, optional): 模型輸出文本，預設為空字串

        Returns:
            dict: {
                "prompt_tokens": int,
                "completion_tokens": int,
                "total_tokens": int,
            }
        """
```

**使用範例**:

```python
# 1. 預設配置使用
from src.llm.api_client import LLMClient

# 使用 .env 中的環境變數
client = LLMClient()
result = client.call_API(
    content="Analyze this blockchain project...",
    prompt="You are a crypto analyst. Extract key information."
)

if result.status == "success":
    print(result.processed_content)
else:
    print(f"Error: {result.error}")

# 2. 明確參數配置
client = LLMClient(
    provider="anthropic",
    model="claude-3-sonnet-20240229",
    temperature=0.3,
    max_completion_tokens=2000,
    api_key="your-anthropic-key"
)

# 3. 依賴注入用於測試
from src.config import Config

def mock_transport(content, prompt):
    return f"Mock response for: {content[:50]}..."

test_config = Config({
    'LLM_PROVIDER': 'openai',
    'OPENAI_API_KEY': 'test-key',
    'MAX_CONTENT_LENGTH': '100000'
})

client = LLMClient(config=test_config, transport=mock_transport)
result = client.call_API("test content", "test prompt")
# result.status == "success", 不調用真實 API

# 4. Token 計算
usage = client.get_token_usage(
    prompt="You are a helpful assistant.",
    completion="I'll help you analyze this content."
)
print(f"Total tokens: {usage['total_tokens']}")
# Output: Total tokens: 12 (基於確定性規則)

# 5. 錯誤處理示例
try:
    client = LLMClient(
        provider="openai",
        temperature=3.0  # 無效參數
    )
except Exception as e:
    if hasattr(e, 'error_type'):
        print(f"Config error: {e.error_type}")  # VALIDATION_ERROR
```

**依賴注入模式**:

```python
# 生產環境 - 從 Config 實例讀取配置後傳入
config = Config()
client = LLMClient(
    provider=config.LLM_PROVIDER,
    model=config.LLM_MODEL,
    api_key=config.get_api_key(config.LLM_PROVIDER),
    config=config
)

# 測試環境 - 直接傳入測試值或 stub 實例
test_client = LLMClient(
    provider="openai",
    model="gpt-3.5-turbo", 
    api_key="test-key",
    transport=lambda content, prompt: "mocked response"
)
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

#### ResponseParser *(MVP 不測試)*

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
                 processed_storage: ProcessedStorage,
                 project: Optional[str] = 'general'):
        """
        初始化處理協調器
        
        Args:
            sqlite_reader: 數據庫讀取器
            web_crawler: 網頁爬取器
            llm_client: LLM API 客戶端
            raw_storage: 原始內容存儲
            processed_storage: 處理結果存儲
            project: 項目名稱，用於檔案命名（預設 'general'）
        """
    
    def process_batch(self, 
                     confidence_filter: Optional[List[str]] = None,
                     result_filter: Optional[List[str]] = None,
                     limit: Optional[int] = None) -> Dict[str, Any]:
        """
        批量處理主流程
        
        Args:
            confidence_filter: 信心度篩選條件
            result_filter: 結果篩選條件  
            limit: 限制處理數量
            
        Returns:
            處理統計結果字典
        """
    
    def get_next_article(self) -> Optional[URLRecord]:
        """
        獲取下一個待處理的文章
        
        Returns:
            下一個 URLRecord 或 None（無更多文章）
        """
    
    def mark_completed(self, article_id: int, success: bool) -> None:
        """
        標記文章處理完成
        
        Args:
            article_id: 文章 ID
            success: 處理是否成功
        """
        
    def mark_failed(self, article_id: int, error: str) -> None:
        """
        標記文章處理失敗
        
        Args:
            article_id: 文章 ID
            error: 錯誤訊息
        """
    
    def get_stats(self) -> Dict[str, Any]:
        """
        獲取處理統計
        
        Returns:
            包含統計數據的字典
        """
```

**使用範例**:

```python
# 1. 依賴注入模式使用
from src.config import Config
from src.coordinator.process_scheduler import ProcessScheduler

config = Config()

# 建構所有組件
components = {
    'sqlite_reader': SQLiteReader(db_path=config.DB_PATH, config=config),
    'web_crawler': WebCrawler(
        timeout=config.CRAWL_TIMEOUT,
        user_agent=config.CRAWL_USER_AGENT,
        javascript_enabled=config.CRAWL_JAVASCRIPT
    ),
    'llm_client': LLMClient(
        provider=config.LLM_PROVIDER,
        model=config.LLM_MODEL,
        api_key=config.get_api_key(config.LLM_PROVIDER)
    ),
    'raw_storage': RawStorage(output_dir=config.OUTPUT_RAW_DIR),
    'processed_storage': ProcessedStorage(output_dir=config.OUTPUT_PROCESSED_DIR)
}

# 初始化 ProcessScheduler
scheduler = ProcessScheduler(**components, project=config.DEFAULT_PROJECT)

# 2. 批量處理
stats = scheduler.process_batch(
    confidence_filter=['high', 'medium'],
    result_filter=['relevant'],
    limit=10
)

print(f"處理完成: {stats}")
# Output: {'total_articles': 10, 'processed_count': 10, 'success_count': 8, 'failed_count': 2, 'remaining_count': 0}

# 3. 測試環境中使用 Mock
from unittest.mock import MagicMock

mock_components = {
    'sqlite_reader': MagicMock(),
    'web_crawler': MagicMock(), 
    'llm_client': MagicMock(),
    'raw_storage': MagicMock(),
    'processed_storage': MagicMock()
}

# 設定 mock 行為
mock_components['sqlite_reader'].query.return_value = [sample_article]
mock_components['web_crawler'].crawl.return_value = MagicMock(status='success', markdown='content')
mock_components['llm_client'].call_API.return_value = MagicMock(status='success', processed_content='processed')

test_scheduler = ProcessScheduler(**mock_components, project='test')
test_stats = test_scheduler.process_batch(confidence_filter=['high'])

# 驗證呼叫順序
mock_components['sqlite_reader'].query.assert_called_once()
mock_components['web_crawler'].crawl.assert_called_once()
```

**錯誤隔離設計**:

ProcessScheduler 採用錯誤隔離機制，確保單個 URL 處理失敗不影響整體流程：

```python
# 錯誤隔離流程示例
def _process_single_article(self, article: URLRecord) -> bool:
    try:
        # 1. 爬取 → 2. LLM 處理 → 3. 存儲
        # 任何步驟失敗都會被捕獲並記錄
        return True
    except Exception as e:
        self.logger.error(f"Single article processing failed for {article.id}: {e}")
        return False  # 失敗不拋出異常，繼續處理下一個
```

### analytics.progress_tracker

#### ProgressReporter **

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

### 錯誤分類（使用 `src/errors.ErrorType`）

**可重試錯誤**：
- `NETWORK_ERROR` - 網路連線問題
- `TIMEOUT_ERROR` - 請求超時
- `HTTP_503_ERROR` - 服務不可用
- `API_RATE_LIMIT` - API 限流

**不可重試錯誤**：
- `HTTP_404_ERROR` - 資源不存在
- `HTTP_403_ERROR` - 存取被拒絕
- `PARSE_ERROR` - 內容解析失敗
- `API_INVALID_REQUEST` - API 請求格式錯誤
- `CONFIG_ERROR` - 配置錯誤
- `VALIDATION_ERROR` - 資料驗證錯誤

### 異常處理模式

使用統一的錯誤分類和重試邏輯：

```python
from src.errors import ErrorType, RetryPolicy

try:
    result = crawler.crawl(url)
except Exception as e:
    error_type = classify_error(e)  # 映射到 ErrorType
    if RetryPolicy.should_retry(error_type):
        # 重試邏輯
        pass
    else:
        # 記錄並繼續下一個，符合 MVP「失敗允許」原則
        logging.error(f"{error_type.value}: {e}")
```

### 重試策略

- **爬蟲重試**：最多 3 次（`Config.CRAWL_RETRIES`），適用可重試錯誤
- **LLM API**：僅限流錯誤重試，避免不必要費用
- **檔案操作**：不重試，立即失敗並記錄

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

本專案採用 pytest，測試結構鏡像 `src/` 目錄，並透過標記區分單元與整合測試。以下提供可執行的測試規範、覆蓋清單與實作範例，對應 [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) 的測試策略。

### 測試執行與基本命令
- 執行全部：`pytest -q`
- 顯示覆蓋率：`pytest --cov=src --cov-report=term-missing -q`
- 僅單元測試：`pytest -m unit -q`
- 排除整合測試：`pytest -m 'not integration' -q`

`pytest.ini` 已預設：
- `testpaths = tests`
- 標記：`unit`（預設專注快速、隔離）、`integration`（涉及多模組或實際 I/O）

### 目錄與命名規範
- 目錄鏡像 `src/`：
  - `tests/input/`、`tests/crawl/`、`tests/llm/`、`tests/storage/`、`tests/coordinator/`、`tests/analytics/`
- 檔名：`tests/<module>/test_<file>.py`（例如：`tests/crawl/test_web_crawler.py`）
- 主流程/CLI：`tests/test_main.py`

### 共用 fixtures（已提供於 `tests/conftest.py`）
- `sample_url_record`：提供最小可用 `URLRecord` 樣本（若模型尚未可用則自動 skip）。
- `tmp_output_dir`：建立隔離的 `raw/` 與 `processed/` 目錄並以環境變數導出，避免污染本地檔案系統。
- `fake_llm_response`：提供簡單的 JSON 字串以測試解析流程。

### 測試類型與標記準則
- `@pytest.mark.unit`：
  - 無網路、無實際 DB/檔案副作用；使用 `monkeypatch`/`mocks`/`tmp_path`。
  - 驗證參數映射、錯誤分流、字串處理、檔名規則、邏輯分支。
- `@pytest.mark.integration`：
  - 涉及實際檔案輸出、目錄結構、（可選）臨時 SQLite、跨模組協作流程。
  - 預設不在 CI 的快速路徑中執行，可在需要時手動觸發。

### 模組測試清單與建議案例（MVP 精簡版）

**保留測試的核心模組**：

1) **input.sqlite_reader**（單元為主，可選整合）
- 參數/環境變數映射：`result/confidence/published_from/published_to` 的預設取值與覆寫邏輯。
- 回傳排序：依 `published` 降序。
- 無結果時回傳空清單而非拋錯。

2) **crawl.web_crawler**（單元）
- 初始化選項的預設/覆寫（`timeout/user_agent/javascript_enabled`）。
- 失敗時 `CrawlResult.status == 'failed'` 與 `error` 類型映射（不觸發真實網路，使用 fake/monkeypatch）。

3) **crawl.retry_handler**（單元）
- `should_retry`：對超時、503 可重試；對 404/403 不重試。
- `retry_crawl`：可重試錯誤時重試指定次數；不可重試錯誤應即時返回/拋出；用 `monkeypatch` 偽造 `sleep` 避免延時。

4) **llm.api_client**（單元）
- 參數/環境變數映射；錯誤傳遞（例如 API 失敗時回傳 `LLMResult(status='failed')` 或拋自定義錯誤）。
- `get_token_usage` 計算規則（對空 completion、一般字串、邊界情況）。
- 嚴禁實際外呼：以 `monkeypatch`/stub 模擬回應。

5) **storage.raw_storage**（單元＋可選整合）
- 檔名規則：`{id}_{project}_{safe_title}.md` 特殊字元的清理策略（空白、斜線、Unicode）。
- 寫檔與內容完整性：使用 `tmp_path` 驗證實際檔案存在與內容相符。

6) **storage.processed_storage**（單元＋可選整合）
- 檔名規則：`{id}_{project}_{safe_title}_processed.md` 與 `raw_storage` 類似的命名規則。
- 寫檔與內容完整性：使用 `tmp_path` 驗證實際檔案存在與內容相符。

7) **coordinator.process_scheduler**（單元）
- 以 stub/fake 注入：`SQLiteReader` 回傳 1 筆、`WebCrawler` 回傳 markdown、`LLMClient` 回傳 processed、`Raw/ProcessedStorage` 回傳路徑。
- 驗證呼叫順序與錯誤隔離：單筆失敗不影響下一筆。

8) **主流程**（`src/main.py`，單元）
- 參數解析：`--confidence/--dry-run/--limit` 預設與覆寫。
- `--dry-run` 不應寫入檔案；外部模組應以 fake 注入驗證無副作用。

**以下模組標註為 MVP 不測試**：
- input.csv_reader *(MVP 不測試)*
- llm.prompt_loader *(MVP 不測試)*
- llm.response_parsers *(MVP 不測試)*
- models.py dataclass 驗證 *(MVP 不測試)*

**Epic 7 觀察性模組 (已完成並有完整測試)**：
- storage.event_storage ✅ - JSONL 事件日誌系統
- storage.progress_storage ✅ - SQLite 進度追蹤和統計
- storage.analytics_storage ✅ - JSON 分析報告生成
- analytics.progress_reporter ✅ - 進度展示和最終報告

### 覆蓋率與品質門檻
- 行覆蓋率目標：≥ 80%；關鍵模組（`crawl/`、`storage/`、`coordinator/`）優先補齊。
- 測試應快速、可重複、無外部依賴；禁止實際網路呼叫與真實 API 花費。
- 對錯誤流程與邊界條件（空值、異常、超時）提供對稱測試。

### 測試資料與 Golden Files（選用）
- 建議建立 `tests/data/` 作為測試輸入（如 `sample_urls.csv`）。
- 對輸出穩定的內容（如處理後 Markdown/JSON）可使用 `tests/golden/` 做快照比對。

以上規範確保在未完成最終實作前即可逐步推進測試撰寫，並為之後的模組落地提供明確、可操作的驗證標準。

---

## 🔧 依賴注入模式指南

### 設計原則

**構造函數注入**: 模組通過構造函數接收外部依賴，避免內部隱式讀取環境變數或配置

**範例接口模式**:
```python
class WebCrawler:
    def __init__(self, timeout: int, user_agent: str, javascript_enabled: bool):
        """接受明確參數而非隱式讀取 Config"""

class LLMClient:
    def __init__(self, provider: str, model: str, api_key: str, temperature: float):
        """接受明確參數而非隱式讀取 Config"""

class ProcessScheduler:
    def __init__(self, sqlite_reader, web_crawler, llm_client, raw_storage, processed_storage):
        """接受依賴實例而非內部創建"""
```

### 測試注入策略

- **生產環境**: 從 Config 實例讀取配置後傳入
- **測試環境**: 直接傳入測試值或 fake 實例
- **隔離原則**: 每個測試使用獨立的 fake 實例
- **介面抽象**: 使用 Protocol/ABC 定義依賴介面便於 mock

### 模組遷移指南

1. 修改構造函數接受明確參數
2. 優先使用傳入參數，config 作為後備
3. 更新呼叫點傳入配置值
4. 測試中注入測試專用值

---

## 📚 相關文檔

- **[CLAUDE.md](../CLAUDE.md)** - 開發指引和模組索引
- **[PRD.md](PRD.md)** - 產品需求和功能規劃
- **[SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)** - 系統架構設計
