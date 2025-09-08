# Phase 9 系統架構文檔

## 🎯 專案概述和目標

### 專案定位
Phase 9 是 LongTail 專案的 URL-to-Markdown 爬蟲系統，從預篩選的高質量文章清單中批量獲取目標 URL，並使用爬蟲工具和 LLM 做內容保存和加工。

### 核心處理流程
```
SQLite / CSV → URL 清單 → 網頁爬取 → 原始 Markdown 保存 + AI 加工 → 結構化輸出
```

### MVP 設計原則
- **單筆順序處理**: 不做併發，簡單可靠
- **失敗允許**: 失敗就記錄日誌，繼續下一個
- **進度追蹤**: 記錄處理狀態，便於監控

## 🏗️ 系統架構設計

### 四層架構模型

```
┌─────────────────────────────────────────┐
│           分析展示層                      │
│  ┌─────────────────────────────────────┐ │
│  │        ProgressReporter             │ │
│  └─────────────────────────────────────┘ │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│           協調控制層                      │
│  ┌─────────────────────────────────────┐ │
│  │       ProcessScheduler              │ │
│  └─────────────────────────────────────┘ │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│           存儲服務層                      │
│  ┌─────────────────────────────────────┐ │
│  │ RawStorage | ProcessedStorage |     │ │
│  │ EventStorage | ProgressStorage     │ │
│  └─────────────────────────────────────┘ │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│           業務邏輯層                      │
│  ┌─────────────────────────────────────┐ │
│  │ SQLiteReader | WebCrawler |         │ │
│  │ LLMClient | PromptLoader            │ │
│  └─────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

### 組件職責劃分

**業務邏輯層**:
- **數據讀取**: SQLiteReader、CSVReader - 支援多種數據源
- **內容爬取**: WebCrawler、RetryHandler - 網頁抓取和重試機制
- **AI 處理**: LLMClient、PromptLoader、ResponseParsers - LLM 調用和結果解析

**存儲服務層**:
- **內容存儲**: RawStorage、ProcessedStorage - 原始和處理後內容
- **狀態管理**: EventStorage、ProgressStorage - 處理事件和進度狀態
- **分析報告**: AnalyticsStorage - 統計數據存儲

**協調控制層**:
- **ProcessScheduler**: 統一協調各組件，控制處理流程

**分析展示層**:
- **ProgressReporter**: 進度展示和最終報告生成

### 架構設計決策

**單向依賴原則**: 上層組件可以調用下層組件，下層不依賴上層
**錯誤隔離**: 單個 URL 處理失敗不影響整體流程
**狀態外部化**: 處理狀態存儲在外部，支援斷點續傳

## 📊 數據流程和狀態管理

### 核心處理流程

```mermaid
graph TD
    A[SQLite/CSV] -->|query| B[SQLiteReader]
    B -->|URL info| C[ProcessScheduler]
    C -->|next article| D[WebCrawler]
    D -->|markdown| E[RawStorage]
    D -->|markdown| F[LLMClient]
    F -->|structured data| G[ProcessedStorage]
    C -->|all events| H[EventStorage]
    C -->|update status| I[ProgressStorage]
    I -->|daily stats| J[AnalyticsStorage]
    J -->|reports| K[ProgressReporter]
```

### 狀態轉換模型

```
處理狀態流轉: pending → processing → success/failed
```

**狀態定義**:
- **pending**: 待處理狀態
- **processing**: 正在處理中  
- **success**: 處理成功
- **failed**: 處理失敗

### 事件驅動設計

系統採用事件驅動模式，關鍵操作都會產生事件記錄：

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

## 🛠️ 技術選型決策

### 核心技術棧

```bash
# 核心依賴
crawl4ai>=0.7.0      # 網頁爬取和 Markdown 轉換
openai>=1.0.0        # OpenAI API 客戶端
anthropic>=0.21.0    # Anthropic API 客戶端（備選）
```

### 選型理由分析

**Crawl4AI**: 
- 專為 AI 場景優化，內建 Markdown 轉換
- 對比 Scrapy: 更輕量，適合 MVP 快速開發

**OpenAI API**:
- 主要 LLM 提供商，API 穩定成熟
- 支援 GPT-5-mini，成本效益平衡

**SQLite3**:
- Python 原生支援，無額外部署依賴
- 適合單機處理場景，符合 MVP 需求

**本地檔案系統**:
- 簡單可靠，避免複雜的分散式存儲
- 便於調試和問題排查

### 架構約束和性能目標

**性能目標**:
- 單篇文章完整處理時間 < 30秒
- 系統連續運行時長 > 24小時無故障
- 內存使用峰值 < 2GB

**架構約束**:
- MVP 階段不支援併發處理
- 不支援分散式部署
- 依賴外部 LLM API，受限於 API 限制

**可擴展性考慮**:
- 模組化設計，便於後續功能擴展
- 支援多種數據源（SQLite/CSV）
- 支援多種 LLM 提供商（OpenAI/Anthropic）

## 🚀 部署架構和環境依賴

### 系統需求

**硬體需求**:
- **CPU**: 2+ 核心
- **記憶體**: 2GB+
- **存儲空間**: 10GB+（處理大量 URLs）
- **網路**: 穩定的網際網路連接

**軟體依賴**:
- **Python**: 3.8+
- **作業系統**: Linux/macOS/Windows
- **外部服務**: OpenAI/Anthropic API

### 部署拓撲

```
單機部署模式:
┌─────────────────┐
│   Phase 9 App   │
├─────────────────│
│ ├── src/        │
│ ├── data/       │
│ ├── prompts/    │
│ └── logs/       │
└─────────────────┘
        │
        ├── 讀取 Phase 8 數據庫
        ├── 調用 LLM API
        └── 輸出本地檔案
```

### 環境配置依賴

系統通過環境變數進行配置管理，**詳細配置說明請參考**: [`.env.example`](../.env.example)

**核心必需配置**：
- `DB_PATH` - 數據庫路徑
- `OPENAI_API_KEY` 或 `ANTHROPIC_API_KEY` - LLM API 金鑰
- 輸出目錄路徑配置

**關鍵運行參數**：
- 爬蟲配置: 超時時間、重試次數、JavaScript 渲染設定、Agent 設定
- LLM 設定: 提供商、模型、溫度參數、Token 限制
- 性能限制: 記憶體、檔案大小、內容長度上限

## 🧪 測試策略

系統採用 **pytest**，測試結構鏡像 `src/` 目錄，便於擴展與定位：

```
tests/
├── input/            # SQLiteReader, CSVReader
├── crawl/            # WebCrawler, RetryHandler
├── llm/              # LLMClient, PromptLoader, ResponseParsers
├── storage/          # Raw/Processed/Event/Progress/AnalyticsStorage
├── coordinator/      # ProcessScheduler
├── analytics/        # ProgressReporter
└── test_main.py      # CLI / 主流程
```

命名規範：`tests/<module>/test_<file>.py`，例如 `tests/crawl/test_web_crawler.py`。

覆蓋重點（最小集合）：
- input: 查詢/篩選/排序/空結果、CSV 逐筆讀取。
- crawl: 超時、UA、JS 開關、錯誤對映；重試策略與不可重試錯誤。
- llm: 模板載入與變數替換、token 統計、錯誤傳遞、回應解析（JSON 驗證）。
- storage: 檔名與目錄規則、結構化輸出格式、事件分類與格式、進度狀態持久化、日報告落檔。
- coordinator: 取得待處理項目、狀態流轉、錯誤隔離。
- analytics: 進度計算、邊界條件。
- main: 參數解析、dry-run 行為、基本配置驗證。

執行與標記：
- `pytest -q`、覆蓋率 `pytest --cov=src/`。
- `pytest.ini` 定義 `unit` / `integration` 標記；預設專注 unit。

實務準則：
- 禁外部依賴：以 mocks/fakes 測 API 與網路；使用 `tmp_path` 隔離 I/O。
- 如需日誌檔案，建議 JSONL + 按分類分檔（示例：`data/logs/{category}_logs/events-YYYY-MM-DD.jsonl`）。

---

## 📚 相關文檔

- **[CLAUDE.md](../CLAUDE.md)** - 開發指引和模組索引
- **[PRD.md](PRD.md)** - 產品需求和功能規劃
- **[IMPLEMENTATION_REFERENCE.md](IMPLEMENTATION_REFERENCE.md)** - 實現參考和 API 文檔
