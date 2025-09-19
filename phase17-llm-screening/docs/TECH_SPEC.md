# Phase 17 LLM篩選模塊 - 技術規格文檔 (Tech Spec)

## 架構概覽

### 系統組件 (MVP版本)
```
phase17-llm-screening/
├── src/
│   ├── config_manager.py     # 配置管理系統
│   ├── database_adapter.py   # Phase 16 數據庫接口
│   ├── chatgpt_screener.py   # ChatGPT API 篩選客戶端
│   └── batch_processor.py    # 批次處理邏輯
├── config/
│   ├── settings.yaml         # 主配置文件
│   ├── .env                  # 環境變數
│   └── prompts/
│       ├── system.txt        # System prompt (角色定義和規則)
│       └── user.txt          # User message 模板 (文章清單)
├── logs/                     # 日誌輸出目錄
├── main.py                   # 主程序入口 (含標準 logging 設定)
└── requirements.txt          # Python 依賴

# MVP 不實作獨立模組：
# └── logging_utils.py       # 日誌管理系統 (改用標準 logging)
```

### 數據流架構
```
Phase 16 SQLite → DatabaseAdapter → BatchProcessor → ChatGPTScreener → 結果回寫
```

## 核心組件設計

### 1. DatabaseAdapter (database_adapter.py)

**職責**: 與 Phase 16 SQLite 數據庫的接口層

```python
class DatabaseAdapter:
    def __init__(self, db_path: str):
        """初始化數據庫連接"""

    def get_unscreened_urls(self, limit: Optional[int] = None) -> List[URLRecord]:
        """獲取未篩選的 URL 記錄"""
        # SQL: SELECT id, title, url, summary, published
        #      FROM urls WHERE result IS NULL AND summary IS NOT NULL AND summary != ''

    def update_screening_results(self, results: List[ScreeningResult]) -> bool:
        """批次更新篩選結果"""
        # SQL: UPDATE urls SET result = ?, confidence = ?, evaluated_at = ? WHERE id = ?

    def get_screening_stats(self) -> Dict[str, int]:
        """獲取篩選統計數據"""
```

**數據模型**:
```python
@dataclass
class URLRecord:
    id: int
    title: str
    url: str
    summary: str
    published: datetime

@dataclass
class ScreeningResult:
    url_id: int
    result: str  # relevant, irrelevant, uncertain
    confidence: str  # high, medium, low
    evaluated_at: datetime
```

### 2. ChatGPTScreener (chatgpt_screener.py)

**職責**: ChatGPT API 調用和結果解析

```python
class ChatGPTScreener:
    def __init__(self, config: Dict[str, Any]):
        """初始化 OpenAI 客戶端和提示詞"""

    def screen_batch(self, articles: List[URLRecord]) -> List[ScreeningResult]:
        """批次篩選文章"""
        # 構建批次請求 prompt
        # 調用 OpenAI API
        # 解析 JSON 響應
        # 返回篩選結果

    def _build_batch_prompt(self, articles: List[URLRecord]) -> str:
        """構建批次處理的 prompt"""

    def _parse_api_response(self, response: str, articles: List[URLRecord]) -> List[ScreeningResult]:
        """解析 API 響應為結構化結果"""
```

**API 調用配置** (來自配置文件注入):
```python
# 從 config/settings.yaml 載入
api_params = {
    'model': self.config.get('chatgpt.model'),
    'max_completion_tokens': self.config.get('chatgpt.max_completion_tokens'),
    'temperature': self.config.get('chatgpt.temperature'),
    'timeout': self.config.get('chatgpt.timeout')
}
```

### 3. BatchProcessor (batch_processor.py)

**職責**: 批次處理邏輯和進度管理

```python
class BatchProcessor:
    def __init__(self, db_adapter: DatabaseAdapter, screener: ChatGPTScreener, batch_size: int):
        """初始化批次處理器"""
        self.batch_size = batch_size  # 從 main.py 的配置系統傳入

    def process_all_unscreened(self) -> ProcessingReport:
        """處理所有未篩選的 URL"""
        # 1. 獲取未篩選 URL 清單
        # 2. 分批處理 (使用 self.batch_size)
        # 3. 自動處理零數批次
        # 4. 生成處理報告

    def process_batch(self, articles: List[URLRecord]) -> BatchResult:
        """處理單個批次"""

    def _chunk_articles(self, articles: List[URLRecord]) -> List[List[URLRecord]]:
        """將文章分組為批次 (使用 self.batch_size)"""
```

**處理報告模型**:
```python
@dataclass
class ProcessingReport:
    total_processed: int
    successful_count: int
    error_count: int
    relevant_count: int
    irrelevant_count: int
    uncertain_count: int
    processing_time: float
    prompt_tokens: int      # 輸入 tokens 總計
    completion_tokens: int  # 輸出 tokens 總計
```

### 4. ConfigManager (config_manager.py)

**職責**: 分層配置管理 (.env + YAML + 預設值)

```python
class ConfigManager:
    def __init__(self, config_dir: str = "config"):
        """載入分層配置"""

    def get_chatgpt_config(self) -> Dict[str, Any]:
        """獲取 ChatGPT API 配置"""

    def get_database_config(self) -> Dict[str, Any]:
        """獲取數據庫配置"""

    def get_processing_config(self) -> Dict[str, Any]:
        """獲取處理配置"""

    def load_system_prompt(self) -> str:
        """載入 system prompt"""

    def load_user_template(self) -> str:
        """載入 user message 模板"""
```

## 配置系統設計

### 環境變數 (.env)
```env
# OpenAI API 配置
OPENAI_API_KEY=sk-xxx
OPENAI_TIMEOUT=120

# 數據庫配置
DB_PATH=../phase16-url-collection/db/rss.db

# 日誌配置
LOG_LEVEL=INFO
LOG_DIR=logs
```

### 主配置文件 (config/settings.yaml) - MVP版本
```yaml
# 核心 MVP 配置
chatgpt:
  model: "gpt-5-mini"
  max_completion_tokens: 8000
  temperature: 1.0
  max_retries: 3

processing:
  batch_size: 50
  # max_concurrent_requests: 1      # MVP不實作並發，順序處理
  enable_progress_callback: true

database:
  connection_timeout: 30
  max_retries: 3

# 可選功能 (MVP暫不實作)
output:
  enable_detailed_logging: false     # MVP使用基本logging
  # save_raw_responses: false       # MVP不保存原始響應
  # export_results_csv: true        # MVP不匯出CSV
```

### System Prompt 示例 (config/prompts/system.txt)
```text
你是專業 Web3 內容分析師。請分析文章是否描述新加密貨幣項目發布。

判斷標準：
• relevant: 明確的新項目/代幣發布、IDO/ICO 公告、項目啟動
• irrelevant: 技術討論、市場分析、教育內容、舊項目更新
• uncertain: 可能相關但資訊不足

對每篇文章返回 JSON 格式：
{"id": int, "result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}

請以 JSON 陣列格式回應所有文章的分析結果。
```

**注意**：此為加密項目篩選示例。實際應用可替換為任何篩選標準，如：科技新聞、財經資訊、學術論文等。

### User Message 模板 (config/prompts/user.txt)
```text
{articles}
```

## API 接口設計

### OpenAI API 調用
```python
def call_openai_api(self, user_message: str) -> str:
    """調用 OpenAI ChatGPT API"""
    response = self.client.chat.completions.create(
        model=self.config['model'],
        messages=[
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message}
        ],
        max_completion_tokens=self.config['max_completion_tokens'],
        temperature=self.config['temperature'],
        timeout=self.config['timeout']
    )
    return response.choices[0].message.content
```

### 批次文章格式 (User Message - 純數據)
```text
ID: 782
標題: Bitcoin ETF Approval Could Drive Massive Adoption
摘要: The SEC is considering approval of spot Bitcoin ETFs...
URL: https://example.com/bitcoin-etf

ID: 4303
標題: How to Use MetaMask: A Complete Guide
摘要: Learn how to set up and use MetaMask wallet...
URL: https://example.com/metamask-guide

...
```

## 錯誤處理策略

### API 錯誤分類
```python
RETRYABLE_ERRORS = [
    'rate_limit_exceeded',
    'timeout',
    'server_error_5xx',
    'network_error'
]

NON_RETRYABLE_ERRORS = [
    'invalid_api_key',
    'quota_exceeded',
    'content_policy_violation',
    'malformed_request'
]
```

### 重試機制
```python
def call_with_retry(self, prompt: str, max_retries: int = 3) -> str:
    """帶重試機制的 API 調用"""
    for attempt in range(max_retries + 1):
        try:
            return self.call_openai_api(prompt)
        except RetryableError as e:
            if attempt < max_retries:
                delay = 2 ** attempt  # 指數退避
                time.sleep(delay)
                continue
            raise
        except NonRetryableError as e:
            raise  # 立即失敗
```

## 日誌系統設計

### 日誌結構 (MVP版本)
```
logs/
├── phase17.log                # 主應用日誌 (MVP: 單一檔案，無輪轉)
└── errors.log                 # 錯誤專用日誌 (MVP: 單一檔案)

# 後續優化功能 (MVP不實作)：
# ├── phase17_YYYY_MM.log      # 月度輪轉 (後續優化)
# ├── api_calls_YYYY_MM.log    # API 調用專用日誌 (後續優化)
# └── raw_responses/           # 原始 API 響應保存 (後續優化)
```

### 日誌格式
```text
2025-09-18 23:30:15,123 - INFO - batch_processor - 開始處理批次: 50 篇文章
2025-09-18 23:30:18,456 - INFO - chatgpt_screener - API 調用成功: 8156 tokens used
2025-09-18 23:30:19,789 - INFO - database_adapter - 更新 50 筆篩選結果
2025-09-18 23:30:20,012 - ERROR - chatgpt_screener - API 調用失敗: rate_limit_exceeded
```

## 效能優化策略

**MVP 策略**: 先以同步處理 + 基礎 logging 為主，確保功能穩定性優於效能優化

### Token 使用優化 (MVP 實作)
- **批次合併**: 50 篇文章/單次 API 請求
- **Prompt 壓縮**: 移除不必要的格式化字符
- **內容截斷**: summary 限制在合理長度內

### 並發控制 (MVP 不實作)
```python
# MVP 策略：順序處理，確保穩定性
MAX_CONCURRENT_REQUESTS = 1  # 避免 rate limit 和複雜度

# 後續優化 (若壓力測試需要，再開 backlog 迭代)：
# - 限制並發請求數量
# - 實作 rate limit 感知
# - 動態調整請求間隔
```

### 記憶體管理 (MVP 實作)
```python
# 分批讀取，避免一次載入所有 URL
BATCH_SIZE = 50
DB_FETCH_LIMIT = 1000  # 每次從數據庫讀取的最大記錄數
```

## 監控指標

### 處理統計
- 總處理文章數
- 各分類結果統計 (relevant/irrelevant/uncertain)
- 處理成功率
- API 調用次數
- prompt_tokens 和 completion_tokens 分別統計

### 效能指標
- 平均處理時間/批次
- API 響應時間
- 錯誤率和重試率
- 記憶體使用量

## 部署考量

### 環境需求
- Python 3.11+
- SQLite 3.35+ (Phase 16 相容性)
- 穩定網路連接 (OpenAI API)

### 外部依賴
```text
openai>=1.0.0
pyyaml>=6.0
python-dotenv>=1.0.0
```

### 執行模式
```bash
# 完整處理
python main.py

# 限制處理數量 (測試用)
python main.py --limit 100

# 乾燥運行 (不寫入數據庫)
python main.py --dry-run

# 僅統計，不處理
python main.py --stats-only
```

---
**技術設計核心原則**: 模塊化、可測試、可維護，專注於 LLM 篩選的核心功能

## MVP 範圍說明 (2025-09-19 更新)

### MVP 實作功能
- ✅ 基本配置管理 (.env + YAML)
- ✅ SQLite 數據庫接口 (讀取/更新)
- ✅ ChatGPT API 批次調用
- ✅ 順序批次處理邏輯
- ✅ CLI 參數支援 (--limit, --dry-run, --stats-only)
- ✅ 基本日誌系統 (文件輸出)
- ✅ 錯誤處理和重試機制
- ✅ 基本統計報告

### 後續優化功能 (MVP 不實作)
- ⏸️ 月度日誌輪轉
- ⏸️ 原始 API 響應保存
- ⏸️ 並發請求處理
- ⏸️ 詳細效能監控
- ⏸️ CSV 結果匯出
- ⏸️ 進階錯誤分類
- ⏸️ Rate limit 動態調整

**變更原因**: 基於老闆意見，簡化過度設計，聚焦核心 MVP 功能，確保 5-7 天內完成開發